"""Consultas sobre vacunaciones compartidas por la API y el asistente."""
from sqlalchemy import extract
from sqlalchemy.orm import Session

from app.models.animal import Animal
from app.models.animal_historial import AnimalHistorial
from app.models.vacunacion import Vacunacion


def nombres_animales(db: Session, ganaderia_id: int) -> dict[str, str | None]:
    """Crotal -> nombre de los animales del censo y del historial."""
    nombres = {c: n for c, n in db.query(AnimalHistorial.crotal, AnimalHistorial.nombre)
               .filter(AnimalHistorial.ganaderia_id == ganaderia_id)}
    nombres.update({c: n for c, n in db.query(Animal.crotal, Animal.nombre)
                    .filter(Animal.ganaderia_id == ganaderia_id)})
    return nombres


def listar(db: Session, ganaderia_id: int, anio: int | None = None) -> list[Vacunacion]:
    q = db.query(Vacunacion).filter(Vacunacion.ganaderia_id == ganaderia_id)
    if anio:
        q = q.filter(extract("year", Vacunacion.fecha) == anio)
    return q.order_by(Vacunacion.fecha.desc(), Vacunacion.id.desc()).all()
