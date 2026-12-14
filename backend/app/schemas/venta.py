from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pydantic import BaseModel, Field, computed_field, model_validator
from app.models.venta import DestinoVenta


class VentaCreate(BaseModel):
    anio: int
    fecha_exacta: date | None = None
    crotal_animal: str
    ganaderia_id: int
    comprador: str | None = None
    precio: Decimal | None = None
    destino: DestinoVenta = DestinoVenta.carne
    notas: str | None = None


class VentaRead(VentaCreate):
    id: int
    historial_id: int | None = None
    peso_canal_kg: Decimal | None = None
    precio_kg: Decimal | None = None
    fecha_liquidacion: date | None = None

    @computed_field
    @property
    def pendiente_liquidar(self) -> bool:
        return self.precio is None

    model_config = {"from_attributes": True}


class LiquidacionRequest(BaseModel):
    """
    Liquidación de una venta a carne: el importe se da con los kg de canal y el €/kg
    (el total se calcula) o directamente como total.
    """
    peso_canal_kg: Decimal | None = Field(default=None, gt=0, max_digits=8, decimal_places=2)
    precio_kg: Decimal | None = Field(default=None, gt=0, max_digits=8, decimal_places=3)
    precio: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    fecha_liquidacion: date | None = None

    @model_validator(mode="after")
    def importe_completo(self) -> "LiquidacionRequest":
        por_kg = self.peso_canal_kg is not None and self.precio_kg is not None
        if (self.peso_canal_kg is None) != (self.precio_kg is None):
            raise ValueError("Indica a la vez los kg de canal y el precio por kg")
        if not por_kg and self.precio is None:
            raise ValueError("Indica los kg de canal y el precio por kg, o el importe total")
        return self

    def importe(self) -> Decimal:
        if self.peso_canal_kg is not None and self.precio_kg is not None:
            return (self.peso_canal_kg * self.precio_kg).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return self.precio  # type: ignore[return-value]
