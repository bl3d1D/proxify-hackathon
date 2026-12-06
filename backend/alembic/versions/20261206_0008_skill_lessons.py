"""Stored lessons and questions for each skill.

Revision ID: 20261206_0008
Revises: 20261205_0007
Create Date: 2026-12-06

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261206_0008"
down_revision: str | None = "20261205_0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "skill_lessons",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("skill_id", sa.Integer(), sa.ForeignKey("skills.id", ondelete="CASCADE")),
        sa.Column("custom_name", sa.String(length=200), nullable=True),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("paragraphs", sa.Text(), nullable=False),
        sa.CheckConstraint(
            "(skill_id IS NOT NULL AND custom_name IS NULL) "
            "OR (skill_id IS NULL AND custom_name IS NOT NULL)",
            name="ck_skill_lessons_one_identity",
        ),
    )
    op.create_index(
        "uq_skill_lesson_catalog",
        "skill_lessons",
        ["skill_id", "number"],
        unique=True,
        sqlite_where=sa.text("skill_id IS NOT NULL"),
    )
    op.create_index(
        "uq_skill_lesson_custom",
        "skill_lessons",
        ["custom_name", "number"],
        unique=True,
        sqlite_where=sa.text("custom_name IS NOT NULL"),
    )
    op.create_table(
        "skill_lesson_questions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "lesson_id",
            sa.Integer(),
            sa.ForeignKey("skill_lessons.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("choices", sa.Text(), nullable=False),
        sa.Column("answer", sa.Integer(), nullable=False),
    )
    op.create_index(
        "uq_skill_lesson_question",
        "skill_lesson_questions",
        ["lesson_id", "position"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("uq_skill_lesson_question", table_name="skill_lesson_questions")
    op.drop_table("skill_lesson_questions")
    op.drop_index("uq_skill_lesson_custom", table_name="skill_lessons")
    op.drop_index("uq_skill_lesson_catalog", table_name="skill_lessons")
    op.drop_table("skill_lessons")
