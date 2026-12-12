from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class PushSuscripcion(Base):
    """
    Un dispositivo (navegador o app instalada) en el que el usuario ha activado las
    notificaciones. Un usuario puede tener varios (móvil y ordenador).
    """
    __tablename__ = "push_suscripciones"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # URL del servicio de notificaciones del navegador: identifica al dispositivo
    endpoint: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    p256dh: Mapped[str] = mapped_column(String(255), nullable=False)
    auth: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


class AvisoEnviado(Base):
    """
    Avisos ya notificados, para no repetirlos. La clave identifica el aviso concreto
    (p. ej. "parto30:15" = aviso de 30 días de la preñez 15).
    """
    __tablename__ = "avisos_enviados"

    clave: Mapped[str] = mapped_column(String(200), primary_key=True)
    ganaderia_id: Mapped[int] = mapped_column(
        ForeignKey("ganaderias.id", ondelete="CASCADE"), nullable=False, index=True
    )
    enviado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
