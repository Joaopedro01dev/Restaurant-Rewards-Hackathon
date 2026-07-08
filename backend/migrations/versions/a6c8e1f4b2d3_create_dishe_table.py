"""create dishe table

Revision ID: a6c8e1f4b2d3
Revises: f2b7c9d1e3a4
Create Date: 2026-07-08 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "a6c8e1f4b2d3"
down_revision = "f2b7c9d1e3a4"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "dishe",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=True),
        sa.Column("price", sa.Float(), nullable=False),
        sa.ForeignKeyConstraint(["category_id"], ["dish_categories.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )


def downgrade():
    op.drop_table("dishe")
