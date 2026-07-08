"""add points required to coupons

Revision ID: e1a4c6d8b9f0
Revises: d9f3a1b7c2e5
Create Date: 2026-07-08 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "e1a4c6d8b9f0"
down_revision = "d9f3a1b7c2e5"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("coupons", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "points_required",
                sa.Integer(),
                nullable=False,
                server_default="0",
            )
        )


def downgrade():
    with op.batch_alter_table("coupons", schema=None) as batch_op:
        batch_op.drop_column("points_required")
