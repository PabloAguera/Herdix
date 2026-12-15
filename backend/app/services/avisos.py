"""
Avisos de la ganadería: se notifican por push a los miembros que activen las
notificaciones (cualquier rol) y se muestran en Inicio.

- Partos previstos: cuando faltan exactamente 30, 10 y 0 días (el mismo día).
- Bovino: a los 9 y a los 21 días de la cubrición (posible celo).
- Equino: a los 9 días del parto (posible celo) y a los 40 (posible fin de ciclo).

Cada aviso solo está activo el día exacto que toca; la notificación se envía una sola
vez (tabla avisos_enviados).
"""
import logging
import threading
from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.animal import Animal
from app.models.ganaderia import Ganaderia, GanaderiaUsuario, TipoGanaderia
from app.models.nacimiento import NacimientoAnio
from app.models.push import AvisoEnviado, PushSuscripcion
from app.models.reproduccion import Prenez
from app.services.push import enviar_a_usuario, push_configurado

logger = logging.getLogger("herdix.avisos")

DIAS_AVISO_PARTO = (30, 10, 0)
DIAS_CELO_BOVINO = (9, 21)
DIAS_TRAS_PARTO_EQUINO = (9, 40)
ZONA = ZoneInfo("Europe/Madrid")


@dataclass
class Aviso:
    clave: str
    tipo: str  # parto | celo | celo_potro | fin_ciclo
    ganaderia_id: int
    crotal: str
    nombre: str
    dias: int
    titulo: str
    mensaje: str
    url: str


def hoy_espana() -> date:
    return datetime.now(ZONA).date()


def _fecha(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def _dias_txt(n: int) -> str:
    return f"{n} día" if n == 1 else f"{n} días"


def avisos_ganaderia(db: Session, ganaderia: Ganaderia, hoy: date) -> list[Aviso]:
    """Avisos activos hoy en la ganadería (solo de animales que siguen en el censo)."""
    gid = ganaderia.id
    nombres = {a.crotal: (a.nombre or a.crotal) for a in db.query(Animal).filter_by(ganaderia_id=gid)}
    avisos: list[Aviso] = []

    prenyeces = db.query(Prenez).filter_by(ganaderia_id=gid).all()
    for p in prenyeces:
        nombre = nombres.get(p.crotal_madre)
        if nombre is None:
            continue

        # Partos previstos: exactamente 30, 10 y 0 días antes
        if not p.confirmado:
            faltan = (p.fecha_esperada_parto - hoy).days
            for n in DIAS_AVISO_PARTO:
                if faltan == n:
                    if faltan > 0:
                        mensaje = (f"Faltan {_dias_txt(faltan)} para el parto previsto de {nombre} "
                                   f"({_fecha(p.fecha_esperada_parto)}).")
                    else:
                        mensaje = f"Hoy es el día previsto para el parto de {nombre}."
                    avisos.append(Aviso(
                        clave=f"parto{n}:{p.id}", tipo="parto", ganaderia_id=gid, crotal=p.crotal_madre,
                        nombre=nombre, dias=faltan, titulo=f"Parto previsto · {nombre}",
                        mensaje=mensaje, url="/reproduccion",
                    ))

        # Bovino: posible celo a los 9 y a los 21 días de la cubrición
        if ganaderia.tipo == TipoGanaderia.bovino:
            desde = (hoy - p.fecha_cubricion).days
            if desde in DIAS_CELO_BOVINO:
                avisos.append(Aviso(
                    clave=f"celo{desde}:{p.id}", tipo="celo", ganaderia_id=gid, crotal=p.crotal_madre,
                    nombre=nombre, dias=desde, titulo=f"Posible celo · {nombre}",
                    mensaje=f"Posible celo: han pasado {_dias_txt(desde)} desde la cubrición de {nombre}.",
                    url="/reproduccion",
                ))

    # Equino: a los 9 días del parto (inicio de celo) y a los 40 (fin de ciclo)
    if ganaderia.tipo == TipoGanaderia.equino:
        vistos: set[tuple[str, date]] = set()  # mellizos: un solo aviso por yegua y parto
        nacimientos = (
            db.query(NacimientoAnio)
            .filter(NacimientoAnio.ganaderia_id == gid, NacimientoAnio.fecha_exacta.is_not(None))
            .all()
        )
        for nac in nacimientos:
            nombre = nombres.get(nac.crotal_madre)
            if nombre is None or (nac.crotal_madre, nac.fecha_exacta) in vistos:
                continue
            vistos.add((nac.crotal_madre, nac.fecha_exacta))
            desde = (hoy - nac.fecha_exacta).days
            if desde in DIAS_TRAS_PARTO_EQUINO:
                if desde == 9:
                    tipo, titulo, motivo = "celo_potro", f"Posible celo · {nombre}", "Posible celo"
                else:
                    tipo, titulo, motivo = "fin_ciclo", f"Posible fin de ciclo · {nombre}", "Posible fin de ciclo"
                avisos.append(Aviso(
                    clave=f"eq{desde}:{gid}:{nac.crotal_madre}:{nac.fecha_exacta.isoformat()}", tipo=tipo,
                    ganaderia_id=gid, crotal=nac.crotal_madre, nombre=nombre, dias=desde, titulo=titulo,
                    mensaje=f"{motivo}: han pasado {_dias_txt(desde)} desde el parto de {nombre}.",
                    url="/nacimientos",
                ))

    return sorted(avisos, key=lambda a: (a.tipo != "parto", a.nombre))


def enviar_avisos_pendientes(db: Session, hoy: date | None = None) -> int:
    """
    Envía por push los avisos activos que aún no se han notificado: uno por aviso y
    animal, a los dispositivos de todos los miembros de la ganadería que hayan activado
    las notificaciones (admin, colaborador o solo lectura). Devuelve cuántos se enviaron.
    Un aviso solo se marca como enviado si llegó al menos a un dispositivo: si nadie
    las tiene activadas o fallan todos los envíos, se vuelve a intentar en la siguiente
    revisión (cada hora, mientras siga siendo el día del aviso).
    """
    if not push_configurado():
        return 0
    hoy = hoy or hoy_espana()
    enviados = 0
    for ganaderia in db.query(Ganaderia).filter(Ganaderia.eliminada_en.is_(None)).all():
        miembros = [
            u for (u,) in db.query(GanaderiaUsuario.usuario_id).filter_by(ganaderia_id=ganaderia.id)
        ]
        con_dispositivo = [
            u for u in miembros if db.query(PushSuscripcion.id).filter_by(usuario_id=u).first() is not None
        ]
        avisos = avisos_ganaderia(db, ganaderia, hoy)
        if not avisos:
            continue
        if not con_dispositivo:
            logger.info("Ganadería %s: %s aviso(s) hoy, pero ningún miembro tiene las notificaciones activadas",
                        ganaderia.id, len(avisos))
            continue
        for aviso in avisos:
            # Se apunta antes de enviar: si hay dos procesos a la vez, solo uno lo envía
            try:
                db.add(AvisoEnviado(clave=aviso.clave, ganaderia_id=ganaderia.id))
                db.commit()
            except IntegrityError:
                db.rollback()
                continue
            llegados = sum(
                enviar_a_usuario(db, usuario_id, aviso.titulo, aviso.mensaje, url=aviso.url, etiqueta=aviso.clave)
                for usuario_id in con_dispositivo
            )
            if llegados == 0:
                # No llegó a nadie: se desmarca para reintentarlo en la próxima revisión
                db.query(AvisoEnviado).filter_by(clave=aviso.clave).delete()
                db.commit()
                logger.warning("Aviso %s no se pudo entregar a ningún dispositivo; se reintentará", aviso.clave)
                continue
            enviados += 1
    if enviados:
        logger.info("Avisos push enviados: %s", enviados)
    return enviados


# ─── Tarea periódica ──────────────────────────────────────────────────────────

INTERVALO_SEG = 60 * 60
HORA_INICIO, HORA_FIN = 9, 21  # no se envía nada de noche (hora de España)


def revisar_avisos_periodicamente(parar: threading.Event) -> None:
    """Cada hora, entre las 9:00 y las 21:00, envía los avisos que toquen."""
    from app.db.database import SessionLocal

    while True:
        if HORA_INICIO <= datetime.now(ZONA).hour < HORA_FIN:
            db = SessionLocal()
            try:
                enviar_avisos_pendientes(db)
            except Exception:  # noqa: BLE001 — un fallo no debe parar la tarea
                logger.exception("Error al enviar los avisos push")
            finally:
                db.close()
        if parar.wait(INTERVALO_SEG):
            return
