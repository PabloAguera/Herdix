"""Consultas sobre ventas compartidas por la API y el asistente."""
from sqlalchemy import func, select
from sqlalchemy.orm import Query, Session

from app.models.animal_historial import AnimalHistorial
from app.models.venta import VentaAnio


def ventas_vigentes(db: Session, ganaderia_id: int) -> Query:
    """
    Ventas que siguen teniendo su salida en el historial.

    Hasta diciembre de 2026, borrar una salida dejaba su venta suelta en ventas_anio.
    Esos registros antiguos siguen en la tabla, así que hay que leer las ventas
    siempre desde aquí y no directamente de VentaAnio. Cada crotal solo puede estar
    una vez en el historial: si tiene varias ventas, la buena es la última.
    """
    ultimas = (
        select(func.max(VentaAnio.id))
        .where(VentaAnio.ganaderia_id == ganaderia_id)
        .group_by(VentaAnio.crotal_animal)
    )
    con_salida = (
        select(AnimalHistorial.crotal)
        .where(AnimalHistorial.ganaderia_id == ganaderia_id, AnimalHistorial.precio.is_not(None))
    )
    return db.query(VentaAnio).filter(
        VentaAnio.ganaderia_id == ganaderia_id,
        VentaAnio.id.in_(ultimas),
        VentaAnio.crotal_animal.in_(con_salida),
    )
