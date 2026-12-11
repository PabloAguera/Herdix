from datetime import date

from pydantic import BaseModel, Field, field_validator


class VacunacionCreate(BaseModel):
    """Misma vacuna y fecha para uno o varios animales del censo: una fila por animal."""
    crotales: list[str] = Field(min_length=1, max_length=500)
    vacuna: str = Field(max_length=150)
    fecha: date

    @field_validator("vacuna")
    @classmethod
    def limpiar_vacuna(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("Indica la vacuna o el tratamiento")
        return v[:1].upper() + v[1:]


class VacunacionRead(BaseModel):
    id: int
    ganaderia_id: int
    crotal_animal: str
    nombre_animal: str | None = None
    vacuna: str
    fecha: date

    model_config = {"from_attributes": True}
