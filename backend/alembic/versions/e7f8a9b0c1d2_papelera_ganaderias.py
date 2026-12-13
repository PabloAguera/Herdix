"""papelera de ganaderías: fecha de eliminación y quién la eliminó

Revision ID: e7f8a9b0c1d2
Revises: d6e7f8a9b0c1
Create Date: 2026-12-13

"""
from alembic import op
import sqlalchemy as sa

revision = "e7f8a9b0c1d2"
down_revision = "d6e7f8a9b0c1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("ganaderias", sa.Column("eliminada_en", sa.DateTime(timezone=True), nullable=True))
    op.add_column("ganaderias", sa.Column("eliminada_por", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_ganaderias_eliminada_por", "ganaderias", "usuarios", ["eliminada_por"], ["id"], ondelete="SET NULL",
    )
    op.create_index("ix_ganaderias_eliminada_en", "ganaderias", ["eliminada_en"])


def downgrade() -> None:
    op.drop_index("ix_ganaderias_eliminada_en", table_name="ganaderias")
    op.drop_constraint("fk_ganaderias_eliminada_por", "ganaderias", type_="foreignkey")
    op.drop_column("ganaderias", "eliminada_por")
    op.drop_column("ganaderias", "eliminada_en")
