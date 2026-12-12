"""censo: el crotal es único dentro de cada ganadería, no en toda la app

Las ganaderías no comparten datos. Si una vende un animal a otra y aún no ha
registrado la baja, la otra tiene que poder darlo de alta igualmente.

Revision ID: c5d6e7f8a9b0
Revises: b4c5d6e7f8a9
Create Date: 2026-12-12

"""
from alembic import op

revision = "c5d6e7f8a9b0"
down_revision = "b4c5d6e7f8a9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("animales_pkey", "animales", type_="primary")
    op.create_primary_key("animales_pkey", "animales", ["crotal", "ganaderia_id"])


def downgrade() -> None:
    # Falla si dos ganaderías tienen ya el mismo crotal en el censo
    op.drop_constraint("animales_pkey", "animales", type_="primary")
    op.create_primary_key("animales_pkey", "animales", ["crotal"])
