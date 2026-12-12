from datetime import date
from decimal import Decimal
from pydantic import BaseModel, Field, model_validator
from app.models.animal import Sexo, RolAnimal
from app.models.animal_historial import MotivoSalida
from app.models.venta import DestinoVenta


class AnimalSalidaRequest(BaseModel):
    """Body para registrar la salida de un animal (venta, muerte, etc.)."""
    crotal: str
    fecha_salida: date
    motivo_salida: MotivoSalida
    precio: Decimal | None = None
    comprador: str | None = None
    destino: DestinoVenta = DestinoVenta.carne
    notas: str | None = None


class VentaLoteRequest(BaseModel):
    """
    Baja de uno o varios animales del censo con los mismos datos (venta, muerte…).
    El precio (de venta o indemnización) es por animal, no el total del lote.
    """
    crotales: list[str] = Field(min_length=1, max_length=500)
    motivo_salida: MotivoSalida = MotivoSalida.venta
    fecha_venta: date
    precio: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    comprador: str | None = None
    destino: DestinoVenta = DestinoVenta.carne
    notas: str | None = None

    @model_validator(mode="after")
    def precio_en_ventas(self) -> "VentaLoteRequest":
        if self.motivo_salida == MotivoSalida.venta and self.precio is None:
            raise ValueError("Indica el precio de la venta")
        return self


class AnimalHistorialRead(BaseModel):
    id: int
    crotal: str
    nombre: str | None
    fecha_nacimiento: date
    sexo: Sexo
    rol: RolAnimal
    composicion_racial: dict
    raza_texto: str | None
    padre_crotal: str | None
    padre_desc: str | None
    madre_crotal: str | None
    ganaderia_id: int
    observaciones: str | None = None
    fecha_salida: date
    motivo_salida: MotivoSalida
    precio: Decimal | None
    comprador: str | None
    notas: str | None

    model_config = {"from_attributes": True}
