from datetime import date
from decimal import Decimal
from enum import Enum as PyEnum

from sqlalchemy import Integer, String, Date, ForeignKey, Text, Numeric, CheckConstraint, Enum
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class DestinoVenta(str, PyEnum):
    carne = "carne"
    vida = "vida"


class VentaAnio(Base):
    """
    Resumen económico anual de transacciones.
    Complementa la información de ANIMALES_HISTORIAL con el detalle financiero.
    Solo se crea si hay transacción económica (venta o indemnización de seguro) o si es una
    venta a carne cuyo precio está pendiente de liquidar.
    """
    __tablename__ = "ventas_anio"
    __table_args__ = (
        CheckConstraint("anio >= 2000 AND anio <= 2100", name="ck_venta_anio_rango"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    anio: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    fecha_exacta: Mapped[date | None] = mapped_column(Date, nullable=True)

    # El animal vendido (siempre en historial, pues ya salió)
    crotal_animal: Mapped[str] = mapped_column(
        String(20), nullable=False, index=True
        # FK blanda a animales_historial
    )

    ganaderia_id: Mapped[int] = mapped_column(
        ForeignKey("ganaderias.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    # Baja de la que sale esta venta. Las ventas sin baja (de salidas borradas antes de
    # diciembre de 2026) se ignoran: ver services/ventas.ventas_vigentes.
    historial_id: Mapped[int | None] = mapped_column(
        ForeignKey("animales_historial.id", ondelete="SET NULL"), nullable=True, index=True
    )

    comprador: Mapped[str | None] = mapped_column(String(200), nullable=True)
    # Vacío mientras una venta a carne está pendiente de liquidar: el animal ya salió hacia el
    # matadero, pero el importe (kg de canal × €/kg) llega días después en la liquidación.
    precio: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    peso_canal_kg: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True)
    precio_kg: Mapped[Decimal | None] = mapped_column(Numeric(8, 3), nullable=True)
    fecha_liquidacion: Mapped[date | None] = mapped_column(Date, nullable=True)
    destino: Mapped[DestinoVenta] = mapped_column(
        Enum(DestinoVenta, name="destino_venta"),
        nullable=False,
        default=DestinoVenta.carne,
        server_default="carne",
    )
    notas: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return f"<VentaAnio id={self.id} anio={self.anio} animal={self.crotal_animal!r} precio={self.precio}>"
