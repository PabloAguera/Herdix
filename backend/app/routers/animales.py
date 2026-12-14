import secrets
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_ganaderia_usuario, require_editor
from app.db.database import get_db
from app.models.animal import PREFIJO_CROTAL_PROVISIONAL, Animal, RolAnimal
from app.models.animal_historial import AnimalHistorial, MotivoSalida
from app.models.compra import CompraAnio
from app.models.crotal_generado import CrotalGenerado
from app.models.ganaderia import Ganaderia, GanaderiaUsuario, RolUsuario
from app.models.nacimiento import NacimientoAnio
from app.models.reproduccion import Prenez
from app.models.venta import VentaAnio
from app.services.ventas import marcar_pendientes
from app.models.vacunacion import Vacunacion
from app.schemas.animal import AnimalCreate, AnimalRead, AnimalUpdate, CrotalUpdate
from app.schemas.animal_historial import AnimalHistorialRead, AnimalSalidaRequest, VentaLoteRequest
from app.schemas.nacimiento import NacimientoCreate, NacimientoRead

router = APIRouter(prefix="/ganaderias/{ganaderia_id}/animales", tags=["animales"])


def _get_animal_o_404(db: Session, crotal: str, ganaderia_id: int) -> Animal:
    animal = db.query(Animal).filter_by(crotal=crotal, ganaderia_id=ganaderia_id).first()
    if not animal:
        raise HTTPException(status_code=404, detail=f"Animal {crotal} no encontrado")
    return animal


def _crotal_en_uso(db: Session, crotal: str, ganaderia_id: int | None = None) -> bool:
    """Si lo tiene algún animal del censo o del histórico (de una ganadería o de todas)."""
    q_censo = db.query(Animal.crotal).filter(Animal.crotal == crotal)
    q_hist = db.query(AnimalHistorial.crotal).filter(AnimalHistorial.crotal == crotal)
    if ganaderia_id is not None:
        q_censo = q_censo.filter(Animal.ganaderia_id == ganaderia_id)
        q_hist = q_hist.filter(AnimalHistorial.ganaderia_id == ganaderia_id)
    return q_censo.first() is not None or q_hist.first() is not None


def _nuevo_crotal_provisional(db: Session) -> str:
    """Genera un crotal provisional aleatorio que no exista ya."""
    for _ in range(10):
        candidato = Animal.generar_crotal_provisional()
        if not _crotal_en_uso(db, candidato):
            return candidato
    raise HTTPException(status_code=500, detail="No se pudo generar un crotal provisional")


# Columnas que guardan un crotal como "FK blanda" y deben seguir al animal si cambia
_REFERENCIAS_CROTAL = [
    (Animal, ("madre_crotal", "padre_crotal")),
    (AnimalHistorial, ("madre_crotal", "padre_crotal")),
    (NacimientoAnio, ("crotal_animal", "crotal_madre", "crotal_padre")),
    (Prenez, ("crotal_madre", "crotal_padre")),
    (CompraAnio, ("crotal_animal",)),
    (VentaAnio, ("crotal_animal",)),
    (Vacunacion, ("crotal_animal",)),
]


# ─── Crotal aleatorio ──────────────────────────────────────────────────────────

# Prefijos de país admitidos por especie (el primero es el predeterminado)
PREFIJOS_CROTAL: dict[str, tuple[str, ...]] = {
    "bovino": ("ES", "PT", "FR"),
    "equino": ("724", "250", "620"),
}


def _digitos(n: int) -> str:
    return "".join(secrets.choice("0123456789") for _ in range(n))


def generar_crotal_aleatorio(tipo: str, prefijo: str) -> str:
    """
    Crotal con el formato de la especie (el mismo que valida el formulario):
    - Bovino ES: 2 dígitos + CC.AA. (01-19) + 8 dígitos → ES + 12 dígitos.
    - Bovino PT/FR: prefijo + 12 dígitos.
    - Equino (UELN): prefijo de país de 3 dígitos + 12 dígitos.
    """
    if tipo == "bovino" and prefijo == "ES":
        return f"ES{_digitos(2)}{secrets.randbelow(19) + 1:02d}{_digitos(8)}"
    return prefijo + _digitos(12)


def _crotal_referenciado(db: Session, crotal: str, ganaderia_id: int | None = None) -> bool:
    """True si el crotal aparece en algún registro (madres, padres, compras, ventas…)."""
    for modelo, columnas in _REFERENCIAS_CROTAL:
        q = db.query(modelo).filter(or_(*(getattr(modelo, c) == crotal for c in columnas)))
        if ganaderia_id is not None:
            q = q.filter(modelo.ganaderia_id == ganaderia_id)
        if q.first() is not None:
            return True
    return False


def _actualizar_referencias(db: Session, viejo: str, nuevo: str, ganaderia_id: int) -> None:
    """Cambia el crotal en todas las columnas que lo referencian dentro de la ganadería."""
    for modelo, columnas in _REFERENCIAS_CROTAL:
        for nombre_col in columnas:
            col = getattr(modelo, nombre_col)
            db.query(modelo).filter(
                modelo.ganaderia_id == ganaderia_id, col == viejo
            ).update({col: nuevo}, synchronize_session=False)


def _tipo_ganaderia(db: Session, ganaderia_id: int) -> str:
    g = db.get(Ganaderia, ganaderia_id)
    return g.tipo.value if g and g.tipo else "bovino"


def _nuevo_crotal_generado(db: Session, ganaderia_id: int, tipo: str, prefijo: str) -> str:
    """
    Genera un crotal con formato oficial que no se haya usado ni reservado nunca y lo
    reserva en crotales_generados (sin commit).
    """
    for _ in range(20):
        candidato = generar_crotal_aleatorio(tipo, prefijo)
        if (
            not _crotal_en_uso(db, candidato)
            and not _crotal_referenciado(db, candidato)
            and db.get(CrotalGenerado, candidato) is None
        ):
            db.add(CrotalGenerado(crotal=candidato, ganaderia_id=ganaderia_id))
            db.flush()
            return candidato
    raise HTTPException(status_code=500, detail="No se pudo generar un crotal libre. Inténtalo de nuevo.")


def _liberar_si_generado(db: Session, crotal: str, ganaderia_id: int) -> None:
    """
    Un crotal introducido a mano tiene prioridad sobre uno que inventó la app: si en esta
    ganadería el crotal lo usa un animal (en el censo o dado de baja) al que se le generó,
    a ese animal se le asigna otro generado y se actualizan sus referencias. Es un arreglo
    interno: no se avisa en la app. Si el crotal generado aún no lo usa nadie (es justo el
    que se acaba de generar en el formulario), no se toca. Un generado de otra ganadería
    no molesta: cada ganadería tiene sus crotales.
    """
    gen = db.get(CrotalGenerado, crotal)
    if gen is None or gen.ganaderia_id != ganaderia_id:
        return
    if not (_crotal_en_uso(db, crotal, ganaderia_id) or _crotal_referenciado(db, crotal, ganaderia_id)):
        return

    gid = ganaderia_id
    tipo = _tipo_ganaderia(db, gid)
    prefijo = crotal[:3] if tipo == "equino" else crotal[:2]
    nuevo = _nuevo_crotal_generado(db, gid, tipo, prefijo)

    # UPDATE masivo de la clave primaria: sacamos de la sesión los objetos con el crotal
    # antiguo para que el identity map no choque si luego se crea un animal con él.
    for obj in list(db.identity_map.values()):
        if isinstance(obj, (Animal, AnimalHistorial)) and obj.crotal == crotal and obj.ganaderia_id == gid:
            db.expunge(obj)
    db.query(Animal).filter(Animal.crotal == crotal, Animal.ganaderia_id == gid).update(
        {Animal.crotal: nuevo}, synchronize_session=False
    )
    db.query(AnimalHistorial).filter(
        AnimalHistorial.crotal == crotal, AnimalHistorial.ganaderia_id == gid
    ).update({AnimalHistorial.crotal: nuevo}, synchronize_session=False)
    _actualizar_referencias(db, crotal, nuevo, gid)
    db.delete(gen)
    db.flush()


def _error_crotal_ocupado(db: Session, crotal: str, ganaderia_id: int) -> HTTPException | None:
    """
    409 si el crotal ya lo tiene un animal del censo de esta ganadería. Que esté en el
    histórico no importa: es el mismo animal que vuelve (recomprado) y sus bajas
    anteriores se conservan. Lo que haya en otras ganaderías tampoco: no se comparten datos.
    """
    animal = db.query(Animal).filter_by(crotal=crotal, ganaderia_id=ganaderia_id).first()
    if animal is None:
        return None
    if animal.nombre:
        return HTTPException(status_code=409, detail=f"El crotal {crotal} ya es de {animal.nombre}")
    return HTTPException(status_code=409, detail=f"El crotal {crotal} ya está en el censo")


@router.get("/crotal-aleatorio")
def crotal_aleatorio(
    ganaderia_id: int,
    prefijo: str | None = None,
    gu: GanaderiaUsuario = Depends(require_editor),
    db: Session = Depends(get_db),
):
    """
    Genera un crotal aleatorio con el formato de la especie de la ganadería que no se
    haya usado nunca: ni en el censo, ni en el histórico, ni en ningún registro.
    Queda reservado (crotales_generados) para que no se le dé a nadie más.
    """
    tipo = _tipo_ganaderia(db, ganaderia_id)
    prefijos = PREFIJOS_CROTAL[tipo]
    prefijo = (prefijo or prefijos[0]).upper()
    if prefijo not in prefijos:
        raise HTTPException(
            status_code=400,
            detail=f"Prefijo no válido para {tipo}: usa {', '.join(prefijos)}",
        )
    crotal = _nuevo_crotal_generado(db, ganaderia_id, tipo, prefijo)
    db.commit()
    return {"crotal": crotal}


# ─── Animales activos ──────────────────────────────────────────────────────────

@router.get("/", response_model=list[AnimalRead])
def listar_animales(
    ganaderia_id: int,
    gu: GanaderiaUsuario = Depends(get_ganaderia_usuario),
    db: Session = Depends(get_db),
):
    """Lista todos los animales activos de la ganadería."""
    return db.query(Animal).filter_by(ganaderia_id=ganaderia_id).all()


@router.post("/", response_model=AnimalRead, status_code=status.HTTP_201_CREATED)
def crear_animal(
    ganaderia_id: int,
    body: AnimalCreate,
    gu: GanaderiaUsuario = Depends(require_editor),
    db: Session = Depends(get_db),
):
    """Añade un animal al censo activo."""
    if body.ganaderia_id != ganaderia_id:
        raise HTTPException(status_code=400, detail="ganaderia_id no coincide con la URL")

    datos = body.model_dump()
    if body.crotal:
        _liberar_si_generado(db, body.crotal, ganaderia_id)
        if error := _error_crotal_ocupado(db, body.crotal, ganaderia_id):
            raise error
        datos["crotal_provisional"] = False
    else:
        datos["crotal"] = _nuevo_crotal_provisional(db)
        datos["crotal_provisional"] = True

    raza_texto = Animal.calcular_raza_texto(body.composicion_racial)
    animal = Animal(**datos, raza_texto=raza_texto, fecha_alta=date.today())
    db.add(animal)
    db.commit()
    db.refresh(animal)
    return animal


@router.get("/{crotal}", response_model=AnimalRead)
def obtener_animal(
    ganaderia_id: int,
    crotal: str,
    gu: GanaderiaUsuario = Depends(get_ganaderia_usuario),
    db: Session = Depends(get_db),
):
    return _get_animal_o_404(db, crotal, ganaderia_id)


@router.patch("/{crotal}", response_model=AnimalRead)
def actualizar_animal(
    ganaderia_id: int,
    crotal: str,
    body: AnimalUpdate,
    gu: GanaderiaUsuario = Depends(require_editor),
    db: Session = Depends(get_db),
):
    """Actualiza campos editables del animal."""
    animal = _get_animal_o_404(db, crotal, ganaderia_id)
    datos = body.model_dump(exclude_unset=True)
    for campo, valor in datos.items():
        setattr(animal, campo, valor)
    if "composicion_racial" in datos:
        animal.raza_texto = Animal.calcular_raza_texto(animal.composicion_racial)
    db.commit()
    db.refresh(animal)
    return animal


@router.patch("/{crotal}/crotal", response_model=AnimalRead)
def cambiar_crotal(
    ganaderia_id: int,
    crotal: str,
    body: CrotalUpdate,
    gu: GanaderiaUsuario = Depends(require_editor),
    db: Session = Depends(get_db),
):
    """
    Sustituye el crotal de un animal (normalmente el provisional por el oficial de la
    Consejería). Cada animal admite UN cambio, sin plazo; después el crotal queda fijo
    para los colaboradores y solo el admin de la ganadería puede corregirlo (erratas).
    Actualiza todas las referencias al crotal antiguo (genealogía, nacimientos,
    preñeces, compras y ventas) en la misma transacción.
    """
    animal = _get_animal_o_404(db, crotal, ganaderia_id)

    if animal.crotal_cambiado and gu.rol != RolUsuario.admin:
        raise HTTPException(
            status_code=403,
            detail="El crotal de este animal ya se cambió una vez. "
                   "Solo el administrador de la ganadería puede corregirlo.",
        )

    nuevo = body.nuevo_crotal
    if nuevo == animal.crotal:
        return animal
    _liberar_si_generado(db, nuevo, ganaderia_id)
    if error := _error_crotal_ocupado(db, nuevo, ganaderia_id):
        raise error

    # Trabajamos con UPDATE masivos: sacamos el objeto de la sesión para que
    # el identity map no choque con el cambio de clave primaria.
    db.expunge(animal)
    db.query(Animal).filter(Animal.crotal == crotal, Animal.ganaderia_id == ganaderia_id).update(
        {Animal.crotal: nuevo, Animal.crotal_provisional: False, Animal.crotal_cambiado: True},
        synchronize_session=False,
    )
    _actualizar_referencias(db, crotal, nuevo, ganaderia_id)
    db.commit()

    return _get_animal_o_404(db, nuevo, ganaderia_id)


@router.delete("/{crotal}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_animal(
    ganaderia_id: int,
    crotal: str,
    gu: GanaderiaUsuario = Depends(require_editor),
    db: Session = Depends(get_db),
):
    """Elimina un animal del censo (borrado físico, solo si fue introducido por error)."""
    animal = _get_animal_o_404(db, crotal, ganaderia_id)
    db.delete(animal)
    db.commit()


def _sacar_del_censo(db: Session, animal: Animal, body: AnimalSalidaRequest) -> AnimalHistorial:
    """
    Pasa el animal del censo al historial y, si hay precio o es una venta a carne pendiente
    de liquidar, anota la venta.
    No hace commit: quien la llama decide cuándo, para poder agrupar varias salidas.
    """
    historial = AnimalHistorial(
        crotal=animal.crotal,
        nombre=animal.nombre,
        fecha_nacimiento=animal.fecha_nacimiento,
        sexo=animal.sexo,
        rol=animal.rol,
        composicion_racial=animal.composicion_racial,
        raza_texto=animal.raza_texto,
        padre_crotal=animal.padre_crotal,
        padre_desc=animal.padre_desc,
        madre_crotal=animal.madre_crotal,
        ganaderia_id=animal.ganaderia_id,
        observaciones=animal.observaciones,
        fecha_salida=body.fecha_salida,
        motivo_salida=body.motivo_salida,
        precio=body.precio,
        comprador=body.comprador,
        notas=body.notas,
    )
    db.add(historial)
    db.flush()  # para tener historial.id

    if body.precio is not None or body.pendiente_liquidar:
        venta = VentaAnio(
            anio=body.fecha_salida.year,
            fecha_exacta=body.fecha_salida,
            crotal_animal=animal.crotal,
            ganaderia_id=animal.ganaderia_id,
            historial_id=historial.id,
            comprador=body.comprador,
            precio=body.precio,
            destino=body.destino,
            notas=body.notas,
        )
        db.add(venta)

    db.delete(animal)
    return historial


@router.post("/{crotal}/salida", response_model=AnimalHistorialRead)
def registrar_salida(
    ganaderia_id: int,
    crotal: str,
    body: AnimalSalidaRequest,
    gu: GanaderiaUsuario = Depends(require_editor),
    db: Session = Depends(get_db),
):
    """
    Registra la salida de un animal (venta, muerte, depredador, sacrificio, cesión).
    Copia sus datos a ANIMALES_HISTORIAL y lo elimina de ANIMALES.
    Si hay precio, también crea un registro en VENTAS_AÑO.
    """
    animal = _get_animal_o_404(db, crotal, ganaderia_id)

    historial = _sacar_del_censo(db, animal, body)
    db.commit()
    db.refresh(historial)
    historial.pendiente_liquidar = body.pendiente_liquidar
    return historial


@router.post("/ventas-lote", response_model=list[AnimalHistorialRead], status_code=status.HTTP_201_CREATED)
def vender_lote(
    ganaderia_id: int,
    body: VentaLoteRequest,
    gu: GanaderiaUsuario = Depends(require_editor),
    db: Session = Depends(get_db),
):
    """
    Da de baja uno o varios animales con el mismo motivo (venta, muerte…), fecha y precio por
    animal (y comprador y destino si es una venta). Cada animal queda como una baja individual.
    Es todo o nada: si alguno no se puede dar de baja, no se registra ninguno.
    """
    crotales = list(dict.fromkeys(body.crotales))  # sin repetidos, en el mismo orden
    encontrados = {
        a.crotal: a
        for a in db.query(Animal).filter(Animal.ganaderia_id == ganaderia_id, Animal.crotal.in_(crotales))
    }

    faltan = [c for c in crotales if c not in encontrados]
    if faltan:
        raise HTTPException(
            status_code=404,
            detail=f"No se ha registrado ninguna baja. Ya no están en el censo: {', '.join(faltan)}",
        )

    posteriores = [a.nombre or a.crotal for a in encontrados.values() if body.fecha_venta <= a.fecha_nacimiento]
    if posteriores:
        raise HTTPException(
            status_code=400,
            detail="No se ha registrado ninguna baja. La fecha debe ser posterior al nacimiento de: "
                   + ", ".join(posteriores),
        )

    ventas = [
        _sacar_del_censo(
            db,
            encontrados[c],
            AnimalSalidaRequest(
                crotal=c,
                fecha_salida=body.fecha_venta,
                motivo_salida=body.motivo_salida,
                precio=body.precio,
                comprador=body.comprador if body.motivo_salida == MotivoSalida.venta else None,
                destino=body.destino,
                notas=body.notas,
                pendiente_liquidar=body.pendiente_liquidar,
            ),
        )
        for c in crotales
    ]
    db.commit()
    for h in ventas:
        h.pendiente_liquidar = body.pendiente_liquidar
    return ventas


# ─── Historial ─────────────────────────────────────────────────────────────────

@router.get("/historial/", response_model=list[AnimalHistorialRead])
def listar_historial(
    ganaderia_id: int,
    gu: GanaderiaUsuario = Depends(get_ganaderia_usuario),
    db: Session = Depends(get_db),
):
    bajas = db.query(AnimalHistorial).filter_by(ganaderia_id=ganaderia_id).all()
    marcar_pendientes(db, ganaderia_id, bajas)
    return bajas


# Animales vendidos con "¿No está en el censo?": nunca estuvieron en el censo
PREFIJO_SIN_CENSO = "HIST-"


@router.delete("/historial/{historial_id}")
def eliminar_historial(
    ganaderia_id: int,
    historial_id: int,
    gu: GanaderiaUsuario = Depends(require_editor),
    db: Session = Depends(get_db),
):
    """
    Deshace una salida registrada por error: borra la entrada del historial y su venta,
    si la tiene, y devuelve el animal al censo activo con los datos que tenía.
    No se devuelve si nunca estuvo en el censo (venta de un animal no registrado) o si
    ya vuelve a estar en él (p. ej. porque se dio de alta otra vez a mano).
    """
    entry = db.query(AnimalHistorial).filter_by(id=historial_id, ganaderia_id=ganaderia_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Registro no encontrado en el historial")
    crotal = entry.crotal
    # Solo la venta de esta baja: si el animal se vendió más veces, las otras se quedan
    db.query(VentaAnio).filter_by(historial_id=entry.id, ganaderia_id=ganaderia_id).delete()

    devuelto = (
        not crotal.startswith(PREFIJO_SIN_CENSO)
        and db.query(Animal.crotal).filter_by(crotal=crotal, ganaderia_id=ganaderia_id).first() is None
    )
    if devuelto:
        db.add(Animal(
            crotal=entry.crotal,
            nombre=entry.nombre,
            fecha_nacimiento=entry.fecha_nacimiento,
            sexo=entry.sexo,
            rol=entry.rol,
            composicion_racial=entry.composicion_racial,
            raza_texto=entry.raza_texto,
            padre_crotal=entry.padre_crotal,
            padre_desc=entry.padre_desc,
            madre_crotal=entry.madre_crotal,
            ganaderia_id=entry.ganaderia_id,
            observaciones=entry.observaciones,
            fecha_alta=None,  # el historial no la guarda
            crotal_provisional=entry.crotal.startswith(PREFIJO_CROTAL_PROVISIONAL),
        ))
    db.delete(entry)
    db.commit()
    return {"devuelto_al_censo": devuelto}


# ─── Nacimientos ───────────────────────────────────────────────────────────────

@router.post("/nacimientos/", response_model=NacimientoRead, status_code=status.HTTP_201_CREATED)
def registrar_nacimiento(
    ganaderia_id: int,
    body: NacimientoCreate,
    gu: GanaderiaUsuario = Depends(require_editor),
    db: Session = Depends(get_db),
):
    """
    Registra un nacimiento y crea automáticamente el ternero en el censo activo
    si su crotal no existe ya. El nombre se genera como 'sexo_nombreMadre'.
    """
    if body.ganaderia_id != ganaderia_id:
        raise HTTPException(status_code=400, detail="ganaderia_id no coincide con la URL")

    # Sin crotal oficial todavía → identificador provisional (editable durante el plazo)
    crotal_provisional = not body.crotal_animal
    if crotal_provisional:
        body.crotal_animal = _nuevo_crotal_provisional(db)

    # Un crotal real tiene prioridad sobre uno que generó la app. Después, si el crotal
    # ya es de un animal del censo de esta ganadería, el nacimiento se le asocia; si no,
    # se crea la cría, siempre que el crotal no lo tenga otro animal.
    if not crotal_provisional:
        _liberar_si_generado(db, body.crotal_animal, ganaderia_id)
    ya_en_censo = not crotal_provisional and db.query(Animal).filter_by(
        crotal=body.crotal_animal, ganaderia_id=ganaderia_id
    ).first() is not None
    if not crotal_provisional and not ya_en_censo:
        if error := _error_crotal_ocupado(db, body.crotal_animal, ganaderia_id):
            raise error

    # Auto-crear el ternero si no existe ya
    if not ya_en_censo:
        madre = db.query(Animal).filter_by(
            crotal=body.crotal_madre, ganaderia_id=ganaderia_id
        ).first()
        madre_ref = (madre.nombre or madre.crotal) if madre else body.crotal_madre

        nombre_ternero = f"{body.sexo.value}_{madre_ref}"

        # Calcular composición racial del ternero
        composicion_racial: dict = {}
        comp_madre = (madre.composicion_racial or {}) if madre else {}

        if body.crotal_padre:
            # Padre en ganadería
            padre = db.query(Animal).filter_by(
                crotal=body.crotal_padre, ganaderia_id=ganaderia_id
            ).first()
            if padre and padre.composicion_racial and comp_madre:
                composicion_racial = Animal.calcular_composicion_hijo(
                    padre.composicion_racial, comp_madre
                )
            elif padre and padre.composicion_racial:
                composicion_racial = padre.composicion_racial
        elif body.padre_ext_raza:
            # Toro externo con raza conocida
            comp_padre_ext = {body.padre_ext_raza: 100}
            if comp_madre:
                composicion_racial = Animal.calcular_composicion_hijo(comp_padre_ext, comp_madre)
            else:
                composicion_racial = comp_padre_ext
        elif comp_madre:
            # Sin padre conocido: hereda la composición de la madre
            composicion_racial = comp_madre

        ternero = Animal(
            crotal=body.crotal_animal,
            nombre=nombre_ternero,
            fecha_nacimiento=body.fecha_exacta or date.today(),
            sexo=body.sexo,
            rol=RolAnimal.recria,
            composicion_racial=composicion_racial,
            raza_texto=Animal.calcular_raza_texto(composicion_racial),
            ganaderia_id=ganaderia_id,
            madre_crotal=body.crotal_madre,
            padre_crotal=body.crotal_padre,
            padre_desc=body.padre_desc,
            fecha_alta=date.today(),
            crotal_provisional=crotal_provisional,
        )
        db.add(ternero)

    # padre_ext_raza es solo para calcular composición del ternero, no se almacena en nacimientos
    nacimiento = NacimientoAnio(**body.model_dump(exclude={"padre_ext_raza"}))
    db.add(nacimiento)
    db.commit()
    db.refresh(nacimiento)
    return nacimiento


@router.get("/nacimientos/", response_model=list[NacimientoRead])
def listar_nacimientos(
    ganaderia_id: int,
    anio: int | None = None,
    gu: GanaderiaUsuario = Depends(get_ganaderia_usuario),
    db: Session = Depends(get_db),
):
    query = db.query(NacimientoAnio).filter_by(ganaderia_id=ganaderia_id)
    if anio:
        query = query.filter_by(anio=anio)
    return query.all()


@router.delete("/nacimientos/{nacimiento_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_nacimiento(
    ganaderia_id: int,
    nacimiento_id: int,
    eliminar_animal: bool = False,
    gu: GanaderiaUsuario = Depends(require_editor),
    db: Session = Depends(get_db),
):
    """
    Elimina un registro de nacimiento. Con ?eliminar_animal=true borra también la cría
    del censo (si ya salió de la ganadería, su historial no se toca).
    """
    nac = db.query(NacimientoAnio).filter_by(
        id=nacimiento_id, ganaderia_id=ganaderia_id
    ).first()
    if not nac:
        raise HTTPException(status_code=404, detail="Nacimiento no encontrado")
    if eliminar_animal:
        db.query(Animal).filter_by(crotal=nac.crotal_animal, ganaderia_id=ganaderia_id).delete()
    db.delete(nac)
    db.commit()
