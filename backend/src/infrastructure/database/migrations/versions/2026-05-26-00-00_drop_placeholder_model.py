"""Drop leftover placeholder model table.

Revision ID: drop_placeholder_model
Revises: e56eb8e4984b
Create Date: 2026-05-26 00:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

revision = "drop_placeholder_model"
down_revision = "e56eb8e4984b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Drop the placeholder table if an existing database still has it."""
    op.execute(sa.text("DROP TABLE IF EXISTS dummy_model"))


def downgrade() -> None:
    """Recreate the placeholder table only when downgrading past this cleanup."""
    op.create_table(
        "dummy_model",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
