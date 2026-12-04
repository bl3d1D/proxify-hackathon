"""Add goals and gap analyses.

Revision ID: 20261204_0004
Revises: 20261204_0003
Create Date: 2026-12-04

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261204_0004"
down_revision: str | None = "20261204_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "goals",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("profile_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=120), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["profile_id"], ["profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_goals_profile_id", "goals", ["profile_id"])
    op.create_table(
        "goal_skills",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("goal_id", sa.Integer(), nullable=False),
        sa.Column("skill_id", sa.Integer(), nullable=True),
        sa.Column("custom_name", sa.String(length=200), nullable=True),
        sa.Column("required_proficiency", sa.String(length=20), nullable=False),
        sa.CheckConstraint(
            "(skill_id IS NOT NULL AND custom_name IS NULL) "
            "OR (skill_id IS NULL AND custom_name IS NOT NULL)",
            name="ck_goal_skills_one_identity",
        ),
        sa.ForeignKeyConstraint(["goal_id"], ["goals.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["skill_id"], ["skills.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_goal_skill_catalog",
        "goal_skills",
        ["goal_id", "skill_id"],
        unique=True,
        sqlite_where=sa.text("skill_id IS NOT NULL"),
    )
    op.create_index(
        "uq_goal_skill_custom",
        "goal_skills",
        ["goal_id", "custom_name"],
        unique=True,
        sqlite_where=sa.text("custom_name IS NOT NULL"),
    )
    op.create_table(
        "gap_analyses",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("goal_id", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(length=20), nullable=False),
        sa.Column("document", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["goal_id"], ["goals.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_gap_analyses_goal_id", "gap_analyses", ["goal_id"])


def downgrade() -> None:
    op.drop_index("ix_gap_analyses_goal_id", table_name="gap_analyses")
    op.drop_table("gap_analyses")
    op.drop_index("uq_goal_skill_custom", table_name="goal_skills")
    op.drop_index("uq_goal_skill_catalog", table_name="goal_skills")
    op.drop_table("goal_skills")
    op.drop_index("ix_goals_profile_id", table_name="goals")
    op.drop_table("goals")
