from datetime import date, datetime, timezone

from sqlalchemy import Date, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class Vacunacion(Base):
    """
    Una vacuna o tratamiento puesto a un animal en una fecha. Un animal puede tener
    varias en el mismo año, también de la misma vacuna (dosis de recuerdo).
    """
    __tablename__ = "vacunaciones"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    ganaderia_id: Mapped[int] = mapped_column(
        ForeignKey("ganaderias.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # FK blanda, como en ventas y compras: el animal puede estar en el censo o en el historial
    crotal_animal: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    vacuna: Mapped[str] = mapped_column(String(150), nullable=False)
    fecha: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    def __repr__(self) -> str:
        return f"<Vacunacion id={self.id} {self.crotal_animal} {self.vacuna!r} {self.fecha}>"
