"""Learning paths, steps, prerequisites, and progress events.

Revision ID: 20261205_0006
Revises: 20261205_0005
Create Date: 2026-12-05

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261205_0006"
down_revision: str | None = "20261205_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "learning_paths",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "goal_id",
            sa.Integer(),
            sa.ForeignKey("goals.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "analysis_id",
            sa.Integer(),
            sa.ForeignKey("gap_analyses.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("total_estimated_minutes", sa.Integer(), nullable=False),
        sa.Column("weekly_minutes", sa.Integer(), nullable=False),
        sa.Column("anchor_date", sa.Date(), nullable=False),
        sa.Column("ai_status", sa.String(length=20), nullable=False),
        sa.Column("fallback_reason", sa.String(length=300), nullable=False),
        sa.Column("critic_document", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_learning_paths_goal_id", "learning_paths", ["goal_id"])
    op.create_table(
        "learning_steps",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "path_id",
            sa.Integer(),
            sa.ForeignKey("learning_paths.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("skill_id", sa.Integer(), sa.ForeignKey("skills.id"), nullable=True),
        sa.Column("custom_name", sa.String(length=200), nullable=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("objectives", sa.Text(), nullable=False),
        sa.Column("estimated_minutes", sa.Integer(), nullable=False),
        sa.Column("priority", sa.Integer(), nullable=False),
        sa.Column("exercise", sa.Text(), nullable=False),
        sa.Column("completion_criteria", sa.Text(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("transfer", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("scheduled_start", sa.Date(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "(skill_id IS NOT NULL AND custom_name IS NULL) "
            "OR (skill_id IS NULL AND custom_name IS NOT NULL)",
            name="ck_learning_steps_one_identity",
        ),
    )
    op.create_index("ix_learning_steps_path_id", "learning_steps", ["path_id"])
    op.create_table(
        "step_prerequisites",
        sa.Column(
            "step_id",
            sa.Integer(),
            sa.ForeignKey("learning_steps.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "prerequisite_step_id",
            sa.Integer(),
            sa.ForeignKey("learning_steps.id", ondelete="CASCADE"),
            primary_key=True,
        ),
    )
    op.create_table(
        "progress_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "step_id",
            sa.Integer(),
            sa.ForeignKey("learning_steps.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("from_status", sa.String(length=20), nullable=False),
        sa.Column("to_status", sa.String(length=20), nullable=False),
        sa.Column("note", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_progress_events_step_id", "progress_events", ["step_id"])


def downgrade() -> None:
    op.drop_index("ix_progress_events_step_id", table_name="progress_events")
    op.drop_table("progress_events")
    op.drop_table("step_prerequisites")
    op.drop_index("ix_learning_steps_path_id", table_name="learning_steps")
    op.drop_table("learning_steps")
    op.drop_index("ix_learning_paths_goal_id", table_name="learning_paths")
    op.drop_table("learning_paths")
