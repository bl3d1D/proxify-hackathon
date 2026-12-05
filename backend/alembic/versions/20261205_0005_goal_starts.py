"""Store the starting stack on each goal.

Revision ID: 20261205_0005
Revises: 20261204_0004
Create Date: 2026-12-05

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261205_0005"
down_revision: str | None = "20261204_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "goal_skills",
        sa.Column("role", sa.String(length=20), nullable=False, server_default="target"),
    )
    op.drop_index("uq_goal_skill_catalog", table_name="goal_skills")
    op.drop_index("uq_goal_skill_custom", table_name="goal_skills")
    op.create_index(
        "uq_goal_skill_catalog",
        "goal_skills",
        ["goal_id", "role", "skill_id"],
        unique=True,
        sqlite_where=sa.text("skill_id IS NOT NULL"),
    )
    op.create_index(
        "uq_goal_skill_custom",
        "goal_skills",
        ["goal_id", "role", "custom_name"],
        unique=True,
        sqlite_where=sa.text("custom_name IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_goal_skill_custom", table_name="goal_skills")
    op.drop_index("uq_goal_skill_catalog", table_name="goal_skills")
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
    op.drop_column("goal_skills", "role")
