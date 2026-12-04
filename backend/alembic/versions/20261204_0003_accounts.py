"""Add accounts and attach each profile to one user.

Revision ID: 20261204_0003
Revises: 20261204_0002
Create Date: 2026-12-04

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261204_0003"
down_revision: str | None = "20261204_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    with op.batch_alter_table("profiles") as batch:
        batch.add_column(sa.Column("user_id", sa.Integer(), nullable=True))
        batch.create_foreign_key(
            "fk_profiles_user_id",
            "users",
            ["user_id"],
            ["id"],
            ondelete="CASCADE",
        )
        batch.create_unique_constraint("uq_profiles_user_id", ["user_id"])
    with op.batch_alter_table("profiles") as batch:
        batch.drop_column("owner_token_hash")


def downgrade() -> None:
    with op.batch_alter_table("profiles") as batch:
        batch.add_column(sa.Column("owner_token_hash", sa.String(length=64), nullable=True))
    op.execute("UPDATE profiles SET owner_token_hash = '' WHERE owner_token_hash IS NULL")
    with op.batch_alter_table("profiles") as batch:
        batch.alter_column("owner_token_hash", existing_type=sa.String(length=64), nullable=False)
        batch.drop_constraint("uq_profiles_user_id", type_="unique")
        batch.drop_constraint("fk_profiles_user_id", type_="foreignkey")
        batch.drop_column("user_id")
    op.drop_table("users")
