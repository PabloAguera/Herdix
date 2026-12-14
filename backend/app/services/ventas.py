"""Consultas sobre ventas compartidas por la API y el asistente."""
from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Query, Session

from app.models.animal_historial import AnimalHistorial
from app.models.venta import VentaAnio


def ventas_vigentes(db: Session, ganaderia_id: int) -> Query:
    """
    Ventas que siguen teniendo su baja en el historial.

    Hasta diciembre de 2026, borrar una salida dejaba su venta suelta en ventas_anio.
    Esos registros antiguos siguen en la tabla sin baja (historial_id nulo), así que hay
    que leer las ventas siempre desde aquí y no directamente de VentaAnio. Un mismo
    animal puede tener varias ventas si se vendió, se recompró y se vendió otra vez.
    Incluye las ventas a carne pendientes de liquidar (sin precio todavía).
    """
    bajas = select(AnimalHistorial.id).where(AnimalHistorial.ganaderia_id == ganaderia_id)
    return db.query(VentaAnio).filter(
        VentaAnio.ganaderia_id == ganaderia_id,
        VentaAnio.historial_id.in_(bajas),
    )


def ids_bajas_pendientes(db: Session, ganaderia_id: int) -> set[int]:
    """Ids de las bajas cuya venta está pendiente de liquidar."""
    return {
        hid for (hid,) in ventas_vigentes(db, ganaderia_id)
        .filter(VentaAnio.precio.is_(None))
        .with_entities(VentaAnio.historial_id)
    }


def marcar_pendientes(db: Session, ganaderia_id: int, bajas: Iterable[AnimalHistorial]) -> None:
    """Rellena `pendiente_liquidar` en cada baja (no es columna: sale de su venta)."""
    pendientes = ids_bajas_pendientes(db, ganaderia_id)
    for h in bajas:
        h.pendiente_liquidar = h.id in pendientes
