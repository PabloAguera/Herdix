"""
Papelera de ganaderías.

Al eliminar una ganadería solo se marca (eliminada_en): deja de verse para todos sus
miembros pero sus datos siguen intactos y el admin la puede restaurar durante
DIAS_PAPELERA días. Pasado ese plazo, una tarea diaria la borra definitivamente.
"""
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.animal import Animal
from app.models.animal_historial import AnimalHistorial
from app.models.compra import CompraAnio
from app.models.crotal_generado import CrotalGenerado
from app.models.ganaderia import Ganaderia, GanaderiaUsuario, Invitacion
from app.models.gasto import Gasto
from app.models.nacimiento import NacimientoAnio
from app.models.push import AvisoEnviado
from app.models.reproduccion import Prenez
from app.models.vacunacion import Vacunacion
from app.models.venta import VentaAnio

logger = logging.getLogger("herdix.papelera")

DIAS_PAPELERA = 30

# Orden de borrado: primero lo que apunta a otras tablas de la ganadería
_TABLAS = [
    VentaAnio, Vacunacion, CompraAnio, NacimientoAnio, Prenez, Gasto, AnimalHistorial,
    Animal, CrotalGenerado, AvisoEnviado, Invitacion, GanaderiaUsuario,
]


def fecha_borrado_definitivo(g: Ganaderia) -> datetime:
    return g.eliminada_en + timedelta(days=DIAS_PAPELERA)


def borrar_definitivamente(db: Session, g: Ganaderia) -> None:
    """Borra la ganadería y todos sus datos (sin commit)."""
    for modelo in _TABLAS:
        db.query(modelo).filter(modelo.ganaderia_id == g.id).delete(synchronize_session=False)
    db.delete(g)


def purgar_caducadas(db: Session, ahora: datetime | None = None) -> int:
    """Borra definitivamente las ganaderías que llevan más de DIAS_PAPELERA en la papelera."""
    limite = (ahora or datetime.now(timezone.utc)) - timedelta(days=DIAS_PAPELERA)
    caducadas = db.query(Ganaderia).filter(
        Ganaderia.eliminada_en.is_not(None), Ganaderia.eliminada_en < limite
    ).all()
    for g in caducadas:
        logger.info("Borrando definitivamente la ganadería %s (%s)", g.id, g.nombre)
        borrar_definitivamente(db, g)
    db.commit()
    return len(caducadas)


def purgar_caducadas_ahora() -> None:
    """Para la tarea diaria del backend: abre su propia sesión."""
    from app.db.database import SessionLocal

    db = SessionLocal()
    try:
        purgar_caducadas(db)
    except Exception:  # noqa: BLE001 — un fallo no debe parar la tarea
        db.rollback()
        logger.exception("Error al vaciar la papelera de ganaderías")
    finally:
        db.close()
