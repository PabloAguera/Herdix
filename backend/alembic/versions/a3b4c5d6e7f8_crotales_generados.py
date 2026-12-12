"""tabla crotales_generados (crotales inventados por la app, solo para el backend)

Revision ID: a3b4c5d6e7f8
Revises: f2a3b4c5d6e7
Create Date: 2026-12-12

"""
from alembic import op
import sqlalchemy as sa

revision = "a3b4c5d6e7f8"
down_revision = "f2a3b4c5d6e7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "crotales_generados",
        sa.Column("crotal", sa.String(20), primary_key=True),
        sa.Column("ganaderia_id", sa.Integer(), sa.ForeignKey("ganaderias.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_crotales_generados_ganaderia_id", "crotales_generados", ["ganaderia_id"])


def downgrade() -> None:
    op.drop_index("ix_crotales_generados_ganaderia_id", table_name="crotales_generados")
    op.drop_table("crotales_generados")
