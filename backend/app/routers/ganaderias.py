import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_ganaderia_usuario, require_admin
from app.db.database import get_db
from app.models.usuario import Usuario
from app.models.ganaderia import Ganaderia, GanaderiaUsuario, Invitacion, RolUsuario, EstadoInvitacion
from app.schemas.ganaderia import (
    GanaderiaCreate, GanaderiaEliminar, GanaderiaPapeleraRead, GanaderiaRead, GanaderiaUpdate,
    InvitacionRead, MiembroRead, MiembroRolUpdate,
)
from app.services.papelera import fecha_borrado_definitivo

router = APIRouter(prefix="/ganaderias", tags=["ganaderías"])


def _con_rol(ganaderia: Ganaderia, rol: RolUsuario) -> GanaderiaRead:
    """GanaderiaRead con el rol del usuario actual (para que el frontend sepa si es admin)."""
    return GanaderiaRead.model_validate(ganaderia).model_copy(update={"mi_rol": rol})


@router.post("/", response_model=GanaderiaRead, status_code=status.HTTP_201_CREATED)
def crear_ganaderia(
    body: GanaderiaCreate,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Crea una nueva ganadería. El creador queda como admin automáticamente.
    Cada usuario puede administrar una sola ganadería por especie (una de bovino y una
    de equino). En otras puede estar sin límite como colaborador o de solo lectura.
    """
    ya_admin = (
        db.query(Ganaderia)
        .join(GanaderiaUsuario, GanaderiaUsuario.ganaderia_id == Ganaderia.id)
        .filter(
            GanaderiaUsuario.usuario_id == current_user.id,
            GanaderiaUsuario.rol == RolUsuario.admin,
            Ganaderia.tipo == body.tipo,
            Ganaderia.eliminada_en.is_(None),  # las de la papelera no cuentan
        )
        .first()
    )
    if ya_admin:
        raise HTTPException(
            status_code=409,
            detail=f"Ya administras una ganadería de {body.tipo.value}: «{ya_admin.nombre}». "
                   "Solo puedes administrar una por especie.",
        )

    ganaderia = Ganaderia(nombre=body.nombre, tipo=body.tipo, created_by=current_user.id)
    db.add(ganaderia)
    db.flush()  # Para obtener el ID antes del commit

    # Añadir al creador como admin
    gu = GanaderiaUsuario(
        ganaderia_id=ganaderia.id,
        usuario_id=current_user.id,
        rol=RolUsuario.admin,
    )
    db.add(gu)
    db.commit()
    db.refresh(ganaderia)
    return _con_rol(ganaderia, RolUsuario.admin)


@router.get("/", response_model=list[GanaderiaRead])
def listar_mis_ganaderias(
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lista todas las ganaderías a las que pertenece el usuario (sin las de la papelera)."""
    filas = (
        db.query(Ganaderia, GanaderiaUsuario.rol)
        .join(GanaderiaUsuario, Ganaderia.id == GanaderiaUsuario.ganaderia_id)
        .filter(GanaderiaUsuario.usuario_id == current_user.id, Ganaderia.eliminada_en.is_(None))
        .all()
    )
    return [_con_rol(g, rol) for g, rol in filas]


# ─── Papelera ──────────────────────────────────────────────────────────────────

@router.get("/papelera", response_model=list[GanaderiaPapeleraRead])
def listar_papelera(
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Ganaderías eliminadas que el usuario administraba y aún puede restaurar."""
    ahora = datetime.now(timezone.utc)
    filas = (
        db.query(Ganaderia)
        .join(GanaderiaUsuario, Ganaderia.id == GanaderiaUsuario.ganaderia_id)
        .filter(
            GanaderiaUsuario.usuario_id == current_user.id,
            GanaderiaUsuario.rol == RolUsuario.admin,
            Ganaderia.eliminada_en.is_not(None),
        )
        .order_by(Ganaderia.eliminada_en.desc())
        .all()
    )
    return [
        GanaderiaPapeleraRead(
            id=g.id, nombre=g.nombre, tipo=g.tipo, eliminada_en=g.eliminada_en,
            borrado_definitivo=fecha_borrado_definitivo(g),
            dias_restantes=max(0, (fecha_borrado_definitivo(g) - ahora).days),
        )
        for g in filas
    ]


@router.post("/{ganaderia_id}/eliminar")
def eliminar_ganaderia(
    ganaderia_id: int,
    body: GanaderiaEliminar,
    gu: GanaderiaUsuario = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """
    Mueve la ganadería a la papelera (solo admin). Deja de verse para todos sus miembros;
    el admin puede restaurarla durante 30 días. Hay que confirmar escribiendo su nombre.
    """
    ganaderia = db.get(Ganaderia, ganaderia_id)
    if body.nombre.strip().casefold() != ganaderia.nombre.strip().casefold():
        raise HTTPException(status_code=400, detail="El nombre no coincide con el de la ganadería")
    ganaderia.eliminada_en = datetime.now(timezone.utc)
    ganaderia.eliminada_por = gu.usuario_id
    db.commit()
    return {"borrado_definitivo": fecha_borrado_definitivo(ganaderia)}


@router.post("/{ganaderia_id}/restaurar", response_model=GanaderiaRead)
def restaurar_ganaderia(
    ganaderia_id: int,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Saca la ganadería de la papelera (solo su admin), con todos sus datos y miembros."""
    ganaderia = db.get(Ganaderia, ganaderia_id)
    es_admin = ganaderia is not None and db.query(GanaderiaUsuario).filter_by(
        ganaderia_id=ganaderia_id, usuario_id=current_user.id, rol=RolUsuario.admin
    ).first() is not None
    if not es_admin:
        raise HTTPException(status_code=403, detail="Solo el administrador puede restaurar la ganadería")
    if ganaderia.eliminada_en is None:
        raise HTTPException(status_code=404, detail="No está en tu papelera")

    otra = (
        db.query(Ganaderia)
        .join(GanaderiaUsuario, GanaderiaUsuario.ganaderia_id == Ganaderia.id)
        .filter(
            GanaderiaUsuario.usuario_id == current_user.id,
            GanaderiaUsuario.rol == RolUsuario.admin,
            Ganaderia.tipo == ganaderia.tipo,
            Ganaderia.eliminada_en.is_(None),
        )
        .first()
    )
    if otra:
        raise HTTPException(
            status_code=409,
            detail=f"Ya administras otra ganadería de {ganaderia.tipo.value}: «{otra.nombre}». "
                   "Solo puedes administrar una por especie.",
        )
    ganaderia.eliminada_en = None
    ganaderia.eliminada_por = None
    db.commit()
    db.refresh(ganaderia)
    return _con_rol(ganaderia, RolUsuario.admin)


@router.patch("/{ganaderia_id}", response_model=GanaderiaRead)
def renombrar_ganaderia(
    ganaderia_id: int,
    body: GanaderiaUpdate,
    gu: GanaderiaUsuario = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Cambia el nombre de la ganadería (solo admin)."""
    nombre = body.nombre.strip()
    if not nombre:
        raise HTTPException(status_code=400, detail="El nombre no puede estar vacío")
    ganaderia = db.get(Ganaderia, ganaderia_id)
    if not ganaderia:
        raise HTTPException(status_code=404, detail="Ganadería no encontrada")
    ganaderia.nombre = nombre
    db.commit()
    db.refresh(ganaderia)
    return _con_rol(ganaderia, gu.rol)


@router.get("/{ganaderia_id}", response_model=GanaderiaRead)
def obtener_ganaderia(
    ganaderia_id: int,
    gu: GanaderiaUsuario = Depends(get_ganaderia_usuario),
    db: Session = Depends(get_db),
):
    """Devuelve los detalles de una ganadería."""
    return _con_rol(db.get(Ganaderia, ganaderia_id), gu.rol)


# ─── Gestión de invitaciones ───────────────────────────────────────────────

@router.post("/{ganaderia_id}/invitaciones", response_model=InvitacionRead)
def crear_invitacion(
    ganaderia_id: int,
    gu: GanaderiaUsuario = Depends(require_admin),
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Solo el admin puede generar enlaces de invitación."""
    token = secrets.token_urlsafe(32)
    inv = Invitacion(
        ganaderia_id=ganaderia_id,
        token=token,
        estado=EstadoInvitacion.activa,
        creada_by=current_user.id,
    )
    db.add(inv)
    db.commit()
    db.refresh(inv)
    return inv


@router.get("/{ganaderia_id}/invitaciones", response_model=list[InvitacionRead])
def listar_invitaciones(
    ganaderia_id: int,
    gu: GanaderiaUsuario = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Lista todas las invitaciones de la ganadería (solo admin)."""
    return db.query(Invitacion).filter_by(ganaderia_id=ganaderia_id).all()


@router.get("/{ganaderia_id}/usuarios", response_model=list[MiembroRead])
def listar_miembros(
    ganaderia_id: int,
    _gu: GanaderiaUsuario = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Lista todos los miembros de la ganadería con su rol (solo admin)."""
    rows = (
        db.query(GanaderiaUsuario, Usuario)
        .join(Usuario, GanaderiaUsuario.usuario_id == Usuario.id)
        .filter(GanaderiaUsuario.ganaderia_id == ganaderia_id)
        .all()
    )
    return [
        MiembroRead(
            usuario_id=u.id,
            nombre=u.nombre,
            email=u.email,
            rol=gu_row.rol,
            joined_at=gu_row.joined_at,
        )
        for gu_row, u in rows
    ]


@router.delete("/{ganaderia_id}/invitaciones/{inv_id}", status_code=status.HTTP_204_NO_CONTENT)
def revocar_invitacion(
    ganaderia_id: int,
    inv_id: int,
    gu: GanaderiaUsuario = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Revoca un enlace de invitación (solo admin)."""
    inv = db.query(Invitacion).filter_by(id=inv_id, ganaderia_id=ganaderia_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Invitación no encontrada")
    inv.estado = EstadoInvitacion.revocada
    db.commit()


@router.patch("/{ganaderia_id}/usuarios/{usuario_id}", response_model=MiembroRead)
def cambiar_rol_miembro(
    ganaderia_id: int,
    usuario_id: int,
    body: MiembroRolUpdate,
    gu: GanaderiaUsuario = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Cambia el rol de un miembro entre solo lectura y colaborador (solo admin)."""
    target = db.query(GanaderiaUsuario).filter_by(
        ganaderia_id=ganaderia_id, usuario_id=usuario_id
    ).first()
    if not target:
        raise HTTPException(status_code=404, detail="Usuario no encontrado en esta ganadería")
    if target.rol == RolUsuario.admin:
        raise HTTPException(status_code=403, detail="No puedes cambiar el rol del administrador")
    target.rol = body.rol
    db.commit()
    db.refresh(target)
    return MiembroRead(
        usuario_id=target.usuario_id,
        nombre=target.usuario.nombre,
        email=target.usuario.email,
        rol=target.rol,
        joined_at=target.joined_at,
    )


@router.delete("/{ganaderia_id}/usuarios/{usuario_id}", status_code=status.HTTP_204_NO_CONTENT)
def expulsar_usuario(
    ganaderia_id: int,
    usuario_id: int,
    gu: GanaderiaUsuario = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Expulsa a un miembro de la ganadería (solo admin)."""
    target = db.query(GanaderiaUsuario).filter_by(
        ganaderia_id=ganaderia_id, usuario_id=usuario_id
    ).first()
    if not target:
        raise HTTPException(status_code=404, detail="Usuario no encontrado en esta ganadería")
    if target.rol == RolUsuario.admin:
        raise HTTPException(status_code=403, detail="No puedes expulsar al administrador")
    db.delete(target)
    db.commit()
