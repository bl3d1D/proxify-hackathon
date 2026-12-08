"""Study notes with links and persisted career chat messages.

Revision ID: 20261208_0009
Revises: 20261206_0008
Create Date: 2026-12-08

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261208_0009"
down_revision: str | None = "20261206_0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "study_notes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "profile_id",
            sa.Integer(),
            sa.ForeignKey("profiles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("content", sa.Text(), nullable=False, server_default=""),
        sa.Column("links_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("skill_name", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_study_notes_profile_id", "study_notes", ["profile_id"])

    op.create_table(
        "career_messages",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "profile_id",
            sa.Integer(),
            sa.ForeignKey("profiles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("role", sa.String(length=20), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("source", sa.String(length=20), nullable=False, server_default="user"),
        sa.Column("model", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("fallback_reason", sa.String(length=300), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_career_messages_profile_id", "career_messages", ["profile_id"])


def downgrade() -> None:
    op.drop_index("ix_career_messages_profile_id", table_name="career_messages")
    op.drop_table("career_messages")
    op.drop_index("ix_study_notes_profile_id", table_name="study_notes")
    op.drop_table("study_notes")
