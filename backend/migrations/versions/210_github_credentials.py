"""Encrypted per-repository credentials, separate from OAuth identity links."""

import sqlalchemy as sa
from alembic import op

revision = "210_github_credentials"
down_revision = "200_github_oauth_identity"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "github_credentials",
        sa.Column(
            "connection_id",
            sa.String(36),
            sa.ForeignKey("github_connections.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("ciphertext", sa.String(2048), nullable=False),
        sa.Column("key_id", sa.String(16), nullable=False),
        sa.Column("expires_at", sa.BigInteger(), nullable=False),
        sa.Column("revoked", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
    )


def downgrade():
    op.drop_table("github_credentials")
