from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user, get_ganaderia_usuario
from app.db.database import get_db
from app.models.ganaderia import Ganaderia, GanaderiaUsuario
from app.models.push import PushSuscripcion
from app.models.usuario import Usuario
from app.services.avisos import avisos_ganaderia, hoy_espana
from app.services.push import enviar_a_usuario, push_configurado

router = APIRouter(prefix="/push", tags=["notificaciones"])


class ClavesSuscripcion(BaseModel):
    p256dh: str = Field(max_length=255)
    auth: str = Field(max_length=255)


class SuscripcionIn(BaseModel):
    endpoint: str = Field(max_length=2000)
    keys: ClavesSuscripcion


class BajaIn(BaseModel):
    endpoint: str = Field(max_length=2000)


def _exigir_configurado() -> None:
    if not push_configurado():
        raise HTTPException(status_code=503, detail="Las notificaciones no están configuradas en el servidor")


@router.get("/clave-publica")
def clave_publica():
    """Clave pública VAPID que el navegador necesita para suscribirse."""
    _exigir_configurado()
    return {"clave": settings.VAPID_PUBLIC_KEY}


@router.post("/suscripciones", status_code=status.HTTP_201_CREATED)
def suscribirse(
    body: SuscripcionIn,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Activa las notificaciones en este dispositivo para el usuario actual."""
    _exigir_configurado()
    s = db.query(PushSuscripcion).filter_by(endpoint=body.endpoint).first()
    if s is None:
        s = PushSuscripcion(endpoint=body.endpoint, usuario_id=current_user.id,
                            p256dh=body.keys.p256dh, auth=body.keys.auth)
        db.add(s)
    else:
        # Mismo dispositivo con otra sesión: pasa a ser de quien está ahora
        s.usuario_id, s.p256dh, s.auth = current_user.id, body.keys.p256dh, body.keys.auth
    db.commit()
    return {"ok": True}


@router.post("/suscripciones/baja")
def darse_de_baja(
    body: BajaIn,
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Desactiva las notificaciones en este dispositivo."""
    db.query(PushSuscripcion).filter_by(endpoint=body.endpoint, usuario_id=current_user.id).delete()
    db.commit()
    return {"ok": True}


@router.post("/prueba")
def notificacion_de_prueba(
    current_user: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Envía una notificación de prueba a los dispositivos del usuario."""
    _exigir_configurado()
    enviadas = enviar_a_usuario(
        db, current_user.id, "Herdix · Prueba",
        "Las notificaciones funcionan. Aquí te llegarán los avisos de partos y celos.",
        url="/dashboard", etiqueta="prueba",
    )
    if enviadas == 0:
        raise HTTPException(status_code=404, detail="No hay ningún dispositivo con las notificaciones activadas")
    return {"enviadas": enviadas}


# ─── Avisos de la ganadería (los mismos que se notifican, para la página de inicio) ──

avisos_router = APIRouter(prefix="/ganaderias/{ganaderia_id}/avisos", tags=["notificaciones"])


class AvisoRead(BaseModel):
    clave: str
    tipo: str
    crotal: str
    nombre: str
    dias: int
    titulo: str
    mensaje: str
    url: str


@avisos_router.get("/", response_model=list[AvisoRead])
def listar_avisos(
    ganaderia_id: int,
    gu: GanaderiaUsuario = Depends(get_ganaderia_usuario),
    db: Session = Depends(get_db),
):
    """Avisos activos hoy: partos previstos, posibles celos y fin de ciclo."""
    return avisos_ganaderia(db, db.get(Ganaderia, ganaderia_id), hoy_espana())
