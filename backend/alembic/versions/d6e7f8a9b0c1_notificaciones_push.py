"""notificaciones push: suscripciones de los dispositivos y avisos ya enviados

Revision ID: d6e7f8a9b0c1
Revises: c5d6e7f8a9b0
Create Date: 2026-12-12

"""
from alembic import op
import sqlalchemy as sa

revision = "d6e7f8a9b0c1"
down_revision = "c5d6e7f8a9b0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "push_suscripciones",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("endpoint", sa.Text(), nullable=False, unique=True),
        sa.Column("p256dh", sa.String(255), nullable=False),
        sa.Column("auth", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_push_suscripciones_usuario_id", "push_suscripciones", ["usuario_id"])
    op.create_table(
        "avisos_enviados",
        sa.Column("clave", sa.String(200), primary_key=True),
        sa.Column("ganaderia_id", sa.Integer(), sa.ForeignKey("ganaderias.id", ondelete="CASCADE"), nullable=False),
        sa.Column("enviado_en", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_avisos_enviados_ganaderia_id", "avisos_enviados", ["ganaderia_id"])


def downgrade() -> None:
    op.drop_index("ix_avisos_enviados_ganaderia_id", table_name="avisos_enviados")
    op.drop_table("avisos_enviados")
    op.drop_index("ix_push_suscripciones_usuario_id", table_name="push_suscripciones")
    op.drop_table("push_suscripciones")
