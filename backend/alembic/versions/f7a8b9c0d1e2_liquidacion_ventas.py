"""ventas a carne pendientes de liquidar: precio opcional, peso canal, €/kg y fecha de liquidación

Revision ID: f7a8b9c0d1e2
Revises: e7f8a9b0c1d2
Create Date: 2026-12-14

"""
from alembic import op
import sqlalchemy as sa

revision = "f7a8b9c0d1e2"
down_revision = "e7f8a9b0c1d2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("ventas_anio", "precio", existing_type=sa.Numeric(10, 2), nullable=True)
    op.add_column("ventas_anio", sa.Column("peso_canal_kg", sa.Numeric(8, 2), nullable=True))
    op.add_column("ventas_anio", sa.Column("precio_kg", sa.Numeric(8, 3), nullable=True))
    op.add_column("ventas_anio", sa.Column("fecha_liquidacion", sa.Date(), nullable=True))


def downgrade() -> None:
    op.drop_column("ventas_anio", "fecha_liquidacion")
    op.drop_column("ventas_anio", "precio_kg")
    op.drop_column("ventas_anio", "peso_canal_kg")
    # Las ventas que sigan pendientes no tienen precio: se borran antes de volver a NOT NULL
    op.execute("DELETE FROM ventas_anio WHERE precio IS NULL")
    op.alter_column("ventas_anio", "precio", existing_type=sa.Numeric(10, 2), nullable=False)
