"""Lesson progress for each step.

Revision ID: 20261205_0007
Revises: 20261205_0006
Create Date: 2026-12-05

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261205_0007"
down_revision: str | None = "20261205_0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "lesson_progress",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "step_id",
            sa.Integer(),
            sa.ForeignKey("learning_steps.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("lesson", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "uq_lesson_progress_step",
        "lesson_progress",
        ["step_id", "lesson"],
        unique=True,
    )
    op.create_index("ix_lesson_progress_step_id", "lesson_progress", ["step_id"])


def downgrade() -> None:
    op.drop_index("ix_lesson_progress_step_id", table_name="lesson_progress")
    op.drop_index("uq_lesson_progress_step", table_name="lesson_progress")
    op.drop_table("lesson_progress")
