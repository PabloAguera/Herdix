"""rol lector (solo lectura) en las ganaderías

Añade el valor 'lector' al enum rol_usuario. Los miembros existentes conservan
su rol: solo las invitaciones que se usen a partir de ahora entran como lector.

Revision ID: d0e1f2a3b4c5
Revises: c9d0e1f2a3b4
Create Date: 2026-12-10

"""
from alembic import op

revision = "d0e1f2a3b4c5"
down_revision = "c9d0e1f2a3b4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TYPE rol_usuario ADD VALUE IF NOT EXISTS 'lector'")


def downgrade() -> None:
    # PostgreSQL no permite quitar un valor de un enum: hay que recrear el tipo.
    # OJO: la versión anterior no tiene solo lectura, así que los lectores pasan
    # a colaborador (podrán editar). Revisa los miembros antes de revertir.
    op.execute("ALTER TYPE rol_usuario RENAME TO rol_usuario_old")
    op.execute("CREATE TYPE rol_usuario AS ENUM ('admin', 'colaborador')")
    op.execute(
        "ALTER TABLE ganaderia_usuarios ALTER COLUMN rol TYPE rol_usuario "
        "USING (CASE rol::text WHEN 'lector' THEN 'colaborador' ELSE rol::text END)::rol_usuario"
    )
    op.execute("DROP TYPE rol_usuario_old")
