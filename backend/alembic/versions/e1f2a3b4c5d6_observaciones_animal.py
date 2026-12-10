"""observaciones de cada animal (texto libre), en el censo y en el historial

Revision ID: e1f2a3b4c5d6
Revises: d0e1f2a3b4c5
Create Date: 2026-12-10

"""
from alembic import op
import sqlalchemy as sa

revision = "e1f2a3b4c5d6"
down_revision = "d0e1f2a3b4c5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("animales", sa.Column("observaciones", sa.Text(), nullable=True))
    op.add_column("animales_historial", sa.Column("observaciones", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("animales_historial", "observaciones")
    op.drop_column("animales", "observaciones")
