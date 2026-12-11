from collections import Counter

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.deps import get_ganaderia_usuario, require_editor
from app.db.database import get_db
from app.models.animal import Animal
from app.models.ganaderia import GanaderiaUsuario
from app.models.vacunacion import Vacunacion
from app.schemas.vacunacion import VacunacionCreate, VacunacionRead
from app.services import vacunaciones as servicio

router = APIRouter(prefix="/ganaderias/{ganaderia_id}/vacunaciones", tags=["vacunación"])


def _con_nombre(v: Vacunacion, nombres: dict[str, str | None]) -> VacunacionRead:
    return VacunacionRead.model_validate(v).model_copy(update={"nombre_animal": nombres.get(v.crotal_animal)})


@router.get("/", response_model=list[VacunacionRead])
def listar_vacunaciones(
    ganaderia_id: int,
    anio: int | None = None,
    gu: GanaderiaUsuario = Depends(get_ganaderia_usuario),
    db: Session = Depends(get_db),
):
    nombres = servicio.nombres_animales(db, ganaderia_id)
    return [_con_nombre(v, nombres) for v in servicio.listar(db, ganaderia_id, anio)]


@router.post("/", response_model=list[VacunacionRead], status_code=status.HTTP_201_CREATED)
def registrar_vacunacion(
    ganaderia_id: int,
    body: VacunacionCreate,
    gu: GanaderiaUsuario = Depends(require_editor),
    db: Session = Depends(get_db),
):
    """Registra la misma vacuna y fecha para uno o varios animales. Todo o nada."""
    crotales = list(dict.fromkeys(body.crotales))
    animales = {
        a.crotal: a
        for a in db.query(Animal).filter(Animal.ganaderia_id == ganaderia_id, Animal.crotal.in_(crotales))
    }
    faltan = [c for c in crotales if c not in animales]
    if faltan:
        raise HTTPException(status_code=404, detail=f"Ya no están en el censo: {', '.join(faltan)}")
    antes = [a.nombre or a.crotal for a in animales.values() if body.fecha < a.fecha_nacimiento]
    if antes:
        raise HTTPException(
            status_code=400,
            detail="La fecha no puede ser anterior al nacimiento de: " + ", ".join(antes),
        )

    # Si ya se usó la misma vacuna con otras mayúsculas, se reutiliza para que agrupen igual
    existente = (
        db.query(Vacunacion.vacuna)
        .filter(Vacunacion.ganaderia_id == ganaderia_id, func.lower(Vacunacion.vacuna) == body.vacuna.lower())
        .first()
    )
    vacuna = existente[0] if existente else body.vacuna

    nuevas = [Vacunacion(ganaderia_id=ganaderia_id, crotal_animal=c, vacuna=vacuna, fecha=body.fecha) for c in crotales]
    db.add_all(nuevas)
    db.commit()
    nombres = {c: a.nombre for c, a in animales.items()}
    return [_con_nombre(v, nombres) for v in nuevas]


@router.delete("/{vacunacion_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_vacunacion(
    ganaderia_id: int,
    vacunacion_id: int,
    gu: GanaderiaUsuario = Depends(require_editor),
    db: Session = Depends(get_db),
):
    v = db.query(Vacunacion).filter_by(id=vacunacion_id, ganaderia_id=ganaderia_id).first()
    if not v:
        raise HTTPException(status_code=404, detail="Registro no encontrado")
    db.delete(v)
    db.commit()


@router.get("/sugerencias", response_model=list[str])
def sugerencias(
    ganaderia_id: int,
    gu: GanaderiaUsuario = Depends(get_ganaderia_usuario),
    db: Session = Depends(get_db),
):
    """Vacunas y tratamientos ya usados, los más frecuentes primero, para autocompletar."""
    usadas = Counter(v for (v,) in db.query(Vacunacion.vacuna).filter(Vacunacion.ganaderia_id == ganaderia_id))
    return [v for v, _ in usadas.most_common(30)]
