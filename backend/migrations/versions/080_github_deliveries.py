"""Retain delivery identity and digest, excluding private webhook payloads."""

import sqlalchemy as sa
from alembic import op

revision = "080_github_deliveries"
down_revision = "070_chunk_vectors"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "github_webhook_deliveries",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "connection_id",
            sa.String(36),
            sa.ForeignKey("github_connections.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("delivery_id", sa.String(36), nullable=False),
        sa.Column("payload_hash", sa.String(64), nullable=False),
        sa.Column("event", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("connection_id", "delivery_id"),
        sa.UniqueConstraint("connection_id", "payload_hash"),
    )
    op.create_index(
        "ix_github_webhook_deliveries_connection_id",
        "github_webhook_deliveries",
        ["connection_id"],
    )


def downgrade():
    op.drop_table("github_webhook_deliveries")
