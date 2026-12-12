from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class CrotalGenerado(Base):
    """
    Crotales que ha inventado la app con el botón "Generar crotal aleatorio".
    Solo lo usa el backend (no se muestra en la app): tienen formato oficial, así que
    podrían coincidir con el crotal real de otro animal. Si alguien introduce a mano un
    crotal que está aquí y ya lo usa un animal, a ese animal se le da otro generado.
    La fila se crea al generar el número, lo que además lo reserva aunque aún no se use.
    """
    __tablename__ = "crotales_generados"

    crotal: Mapped[str] = mapped_column(String(20), primary_key=True)
    ganaderia_id: Mapped[int] = mapped_column(
        ForeignKey("ganaderias.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    def __repr__(self) -> str:
        return f"<CrotalGenerado {self.crotal} ganaderia={self.ganaderia_id}>"
