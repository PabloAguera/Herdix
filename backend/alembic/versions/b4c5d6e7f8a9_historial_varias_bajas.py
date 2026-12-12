"""historial con id propio: un mismo crotal puede tener varias bajas

Un animal se puede vender, volver a comprar y vender otra vez, o pasar de una
ganadería de Herdly a otra. Antes la clave del historial era el crotal y la
segunda baja fallaba. Ahora cada baja tiene su id y cada venta apunta a su baja.

Revision ID: b4c5d6e7f8a9
Revises: a3b4c5d6e7f8
Create Date: 2026-12-12

"""
from alembic import op
import sqlalchemy as sa

revision = "b4c5d6e7f8a9"
down_revision = "a3b4c5d6e7f8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # animales_historial: PK crotal → PK id (SERIAL); el crotal queda indexado, no único
    op.drop_constraint("animales_historial_pkey", "animales_historial", type_="primary")
    op.execute("ALTER TABLE animales_historial ADD COLUMN id SERIAL")
    op.create_primary_key("animales_historial_pkey", "animales_historial", ["id"])
    op.create_index("ix_animales_historial_crotal", "animales_historial", ["crotal"])

    # ventas_anio: cada venta apunta a su baja
    op.add_column("ventas_anio", sa.Column("historial_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_ventas_anio_historial_id", "ventas_anio", "animales_historial",
        ["historial_id"], ["id"], ondelete="SET NULL",
    )
    op.create_index("ix_ventas_anio_historial_id", "ventas_anio", ["historial_id"])

    # Hasta ahora la venta válida de un crotal era la última de la ganadería, siempre
    # que su baja tuviera precio (las anteriores quedaron sueltas al borrar salidas).
    op.execute("""
        UPDATE ventas_anio v
        SET historial_id = h.id
        FROM animales_historial h
        WHERE h.crotal = v.crotal_animal
          AND h.ganaderia_id = v.ganaderia_id
          AND h.precio IS NOT NULL
          AND v.id = (
              SELECT max(v2.id) FROM ventas_anio v2
              WHERE v2.ganaderia_id = v.ganaderia_id AND v2.crotal_animal = v.crotal_animal
          )
    """)


def downgrade() -> None:
    # Falla si algún crotal tiene ya más de una baja (no se pueden volver a juntar)
    op.drop_index("ix_ventas_anio_historial_id", table_name="ventas_anio")
    op.drop_constraint("fk_ventas_anio_historial_id", "ventas_anio", type_="foreignkey")
    op.drop_column("ventas_anio", "historial_id")

    op.drop_index("ix_animales_historial_crotal", table_name="animales_historial")
    op.drop_constraint("animales_historial_pkey", "animales_historial", type_="primary")
    op.drop_column("animales_historial", "id")
    op.create_primary_key("animales_historial_pkey", "animales_historial", ["crotal"])
