"""Drop lesson vocabulary id.

Revision ID: drop_lesson_vocabulary_id
Revises: 96564ab92513
Create Date: 2026-05-12 11:42:00.000000

"""

import sqlalchemy as sa
from alembic import op

revision = "drop_lesson_vocabulary_id"
down_revision = "96564ab92513"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Run the migration."""
    op.drop_constraint("lessons_vocabulary_id_fkey", "lessons", type_="foreignkey")
    op.drop_column("lessons", "vocabulary_id")


def downgrade() -> None:
    """Undo the migration."""
    op.add_column("lessons", sa.Column("vocabulary_id", sa.BigInteger(), nullable=False))
    op.create_foreign_key(
        "lessons_vocabulary_id_fkey",
        "lessons",
        "vocabulary",
        ["vocabulary_id"],
        ["id"],
    )
