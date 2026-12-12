"""Envío de notificaciones push (Web Push con claves VAPID)."""
import json
import logging

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.push import PushSuscripcion

logger = logging.getLogger("herdix.push")


def push_configurado() -> bool:
    return bool(settings.VAPID_PUBLIC_KEY and settings.VAPID_PRIVATE_KEY)


def _enviar(suscripcion: dict, datos: str) -> None:
    """Envía una notificación a un dispositivo. Aparte para poder simularlo en los tests."""
    from pywebpush import webpush  # import perezoso: solo hace falta si se envía algo

    contacto = settings.VAPID_EMAIL or settings.EMAIL_REMITENTE or "admin@herdix.app"
    webpush(
        subscription_info=suscripcion,
        data=datos,
        vapid_private_key=settings.VAPID_PRIVATE_KEY,
        vapid_claims={"sub": contacto if contacto.startswith("mailto:") else f"mailto:{contacto}"},
        ttl=24 * 60 * 60,  # si el móvil está apagado, el aviso le llega hasta un día después
        timeout=10,
    )


def enviar_a_usuario(db: Session, usuario_id: int, titulo: str, cuerpo: str, url: str = "/", etiqueta: str | None = None) -> int:
    """
    Envía la notificación a todos los dispositivos del usuario. Devuelve a cuántos llegó.
    Los dispositivos que ya no existen (notificaciones desactivadas, app borrada) se
    eliminan para no volver a intentarlo.
    """
    datos = json.dumps({"titulo": titulo, "cuerpo": cuerpo, "url": url, "etiqueta": etiqueta}, ensure_ascii=False)
    enviados = 0
    for s in db.query(PushSuscripcion).filter_by(usuario_id=usuario_id).all():
        try:
            _enviar({"endpoint": s.endpoint, "keys": {"p256dh": s.p256dh, "auth": s.auth}}, datos)
            enviados += 1
        except Exception as e:  # noqa: BLE001 — un dispositivo que falla no debe parar al resto
            estado = getattr(getattr(e, "response", None), "status_code", None)
            if estado in (404, 410):
                db.delete(s)
                db.commit()
                logger.info("Suscripción push caducada eliminada (usuario %s)", usuario_id)
            else:
                logger.warning("No se pudo enviar una notificación push al usuario %s: %s", usuario_id, e)
    return enviados
