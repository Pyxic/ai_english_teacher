"""Add lesson messages.

Revision ID: add_lesson_messages
Revises: 7c87a78ce5c9
Create Date: 2026-05-19 13:30:00.000000

"""

import sqlalchemy as sa
from alembic import op

revision = "add_lesson_messages"
down_revision = "7c87a78ce5c9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Run the migration."""
    op.create_table(
        "lesson_messages",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("lesson_id", sa.BigInteger(), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("sequence", sa.Integer(), nullable=False),
        sa.Column("source_message_id", sa.String(length=120), nullable=True),
        sa.Column("transcript_confidence", sa.Float(), nullable=True),
        sa.Column("message_metadata", sa.JSON(), nullable=True),
        sa.Column("source_created_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["lesson_id"], ["lessons.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("lesson_id", "sequence", name="uq_lesson_messages_lesson_sequence"),
        sa.UniqueConstraint("lesson_id", "source_message_id", name="uq_lesson_messages_lesson_source_message_id"),
    )
    op.create_index(op.f("ix_lesson_messages_lesson_id"), "lesson_messages", ["lesson_id"], unique=False)
    op.drop_column("lessons", "transcript")


def downgrade() -> None:
    """Undo the migration."""
    op.add_column("lessons", sa.Column("transcript", sa.Text(), nullable=True))
    op.drop_index(op.f("ix_lesson_messages_lesson_id"), table_name="lesson_messages")
    op.drop_table("lesson_messages")
