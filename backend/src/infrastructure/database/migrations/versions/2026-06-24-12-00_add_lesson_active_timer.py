"""Add lesson active timer fields.

Revision ID: add_lesson_active_timer
Revises: drop_placeholder_model
Create Date: 2026-06-24 12:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

revision = "add_lesson_active_timer"
down_revision = "drop_placeholder_model"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Run the migration."""
    op.add_column(
        "lessons",
        sa.Column("active_duration_seconds", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column("lessons", sa.Column("active_started_at", sa.DateTime(), nullable=True))
    op.add_column("lessons", sa.Column("active_last_seen_at", sa.DateTime(), nullable=True))
    op.alter_column("lessons", "active_duration_seconds", server_default=None)


def downgrade() -> None:
    """Undo the migration."""
    op.drop_column("lessons", "active_last_seen_at")
    op.drop_column("lessons", "active_started_at")
    op.drop_column("lessons", "active_duration_seconds")
