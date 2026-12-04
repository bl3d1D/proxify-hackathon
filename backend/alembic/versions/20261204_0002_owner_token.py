"""Add an owner token hash to profiles.

Revision ID: 20261204_0002
Revises: 20261204_0001
Create Date: 2026-12-04

"""

import hashlib
import secrets
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261204_0002"
down_revision: str | None = "20261204_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("profiles", sa.Column("owner_token_hash", sa.String(length=64), nullable=True))
    connection = op.get_bind()
    rows = connection.execute(sa.text("SELECT id FROM profiles")).fetchall()
    for row in rows:
        digest = hashlib.sha256(secrets.token_bytes(32)).hexdigest()
        connection.execute(
            sa.text("UPDATE profiles SET owner_token_hash = :digest WHERE id = :profile_id"),
            {"digest": digest, "profile_id": row[0]},
        )
    with op.batch_alter_table("profiles") as batch:
        batch.alter_column("owner_token_hash", existing_type=sa.String(length=64), nullable=False)


def downgrade() -> None:
    with op.batch_alter_table("profiles") as batch:
        batch.drop_column("owner_token_hash")
