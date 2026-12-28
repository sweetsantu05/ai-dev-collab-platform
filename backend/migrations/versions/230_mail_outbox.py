"""Encrypted, retryable transactional mail outbox."""

import sqlalchemy as sa
from alembic import op

revision = "230_mail_outbox"
down_revision = "220_webhook_processing"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "mail_outbox",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("event_key", sa.String(160), nullable=False, unique=True),
        sa.Column("recipient", sa.String(254), nullable=False),
        sa.Column("purpose", sa.String(32), nullable=False),
        sa.Column("encrypted_payload", sa.Text(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="queued"),
        sa.Column("attempt", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("dispatch_after", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("lease_until", sa.Integer(), nullable=True),
        sa.Column("error", sa.String(120), nullable=True),
        sa.CheckConstraint("status in ('queued','running','sent','failed')"),
    )
    op.create_index("ix_mail_outbox_due", "mail_outbox", ["status", "dispatch_after"])


def downgrade():
    op.drop_index("ix_mail_outbox_due", table_name="mail_outbox")
    op.drop_table("mail_outbox")
