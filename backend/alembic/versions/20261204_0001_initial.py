"""Initial profile schema.

Revision ID: 20261204_0001
Revises:
Create Date: 2026-12-04

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261204_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "skills",
        sa.Column("id", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("parent_id", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(["parent_id"], ["skills.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "profiles",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column("weekly_minutes", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "profile_skills",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("profile_id", sa.Integer(), nullable=False),
        sa.Column("skill_id", sa.Integer(), nullable=True),
        sa.Column("custom_name", sa.String(length=200), nullable=True),
        sa.Column("proficiency", sa.String(length=20), nullable=False),
        sa.Column("years_experience", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "(skill_id IS NOT NULL AND custom_name IS NULL) "
            "OR (skill_id IS NULL AND custom_name IS NOT NULL)",
            name="ck_profile_skills_one_identity",
        ),
        sa.ForeignKeyConstraint(["profile_id"], ["profiles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["skill_id"], ["skills.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_profile_skills_profile_id", "profile_skills", ["profile_id"])
    op.create_index(
        "uq_profile_skill_catalog",
        "profile_skills",
        ["profile_id", "skill_id"],
        unique=True,
        sqlite_where=sa.text("skill_id IS NOT NULL"),
    )
    op.create_index(
        "uq_profile_skill_custom",
        "profile_skills",
        ["profile_id", "custom_name"],
        unique=True,
        sqlite_where=sa.text("custom_name IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_profile_skill_custom", table_name="profile_skills")
    op.drop_index("uq_profile_skill_catalog", table_name="profile_skills")
    op.drop_index("ix_profile_skills_profile_id", table_name="profile_skills")
    op.drop_table("profile_skills")
    op.drop_table("profiles")
    op.drop_table("skills")
