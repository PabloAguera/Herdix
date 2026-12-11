"""tabla vacunaciones (vacunas y tratamientos de cada animal)

Revision ID: f2a3b4c5d6e7
Revises: e1f2a3b4c5d6
Create Date: 2026-12-11

"""
from alembic import op
import sqlalchemy as sa

revision = "f2a3b4c5d6e7"
down_revision = "e1f2a3b4c5d6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "vacunaciones",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("ganaderia_id", sa.Integer(), sa.ForeignKey("ganaderias.id", ondelete="CASCADE"), nullable=False),
        sa.Column("crotal_animal", sa.String(20), nullable=False),
        sa.Column("vacuna", sa.String(150), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_vacunaciones_ganaderia_id", "vacunaciones", ["ganaderia_id"])
    op.create_index("ix_vacunaciones_crotal_animal", "vacunaciones", ["crotal_animal"])
    op.create_index("ix_vacunaciones_fecha", "vacunaciones", ["fecha"])


def downgrade() -> None:
    op.drop_index("ix_vacunaciones_fecha", table_name="vacunaciones")
    op.drop_index("ix_vacunaciones_crotal_animal", table_name="vacunaciones")
    op.drop_index("ix_vacunaciones_ganaderia_id", table_name="vacunaciones")
    op.drop_table("vacunaciones")
