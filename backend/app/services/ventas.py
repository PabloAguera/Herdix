"""Consultas sobre ventas compartidas por la API y el asistente."""
from sqlalchemy import select
from sqlalchemy.orm import Query, Session

from app.models.animal_historial import AnimalHistorial
from app.models.venta import VentaAnio


def ventas_vigentes(db: Session, ganaderia_id: int) -> Query:
    """
    Ventas que siguen teniendo su baja en el historial (con precio).

    Hasta diciembre de 2026, borrar una salida dejaba su venta suelta en ventas_anio.
    Esos registros antiguos siguen en la tabla sin baja (historial_id nulo), así que hay
    que leer las ventas siempre desde aquí y no directamente de VentaAnio. Un mismo
    animal puede tener varias ventas si se vendió, se recompró y se vendió otra vez.
    """
    con_precio = (
        select(AnimalHistorial.id)
        .where(AnimalHistorial.ganaderia_id == ganaderia_id, AnimalHistorial.precio.is_not(None))
    )
    return db.query(VentaAnio).filter(
        VentaAnio.ganaderia_id == ganaderia_id,
        VentaAnio.historial_id.in_(con_precio),
    )
