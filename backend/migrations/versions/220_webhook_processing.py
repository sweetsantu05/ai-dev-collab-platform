"""Durable processing state for signed GitHub deliveries."""

import sqlalchemy as sa
from alembic import op

revision = "220_webhook_processing"
down_revision = "210_github_credentials"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("github_webhook_deliveries") as table:
        table.add_column(sa.Column("action", sa.String(32), nullable=False, server_default=""))
        table.add_column(sa.Column("status", sa.String(16), nullable=False, server_default="succeeded"))
        table.add_column(sa.Column("attempt", sa.Integer(), nullable=False, server_default="0"))
        table.add_column(sa.Column("dispatch_after", sa.Integer(), nullable=False, server_default="0"))
        table.add_column(sa.Column("lease_until", sa.Integer(), nullable=True))
        table.add_column(sa.Column("error", sa.String(160), nullable=True))
    op.create_index(
        "ix_github_webhook_dispatch",
        "github_webhook_deliveries",
        ["status", "dispatch_after"],
    )


def downgrade():
    op.drop_index("ix_github_webhook_dispatch", table_name="github_webhook_deliveries")
    with op.batch_alter_table("github_webhook_deliveries") as table:
        table.drop_column("error")
        table.drop_column("lease_until")
        table.drop_column("dispatch_after")
        table.drop_column("attempt")
        table.drop_column("status")
        table.drop_column("action")
