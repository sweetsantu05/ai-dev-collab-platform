"""Persistent issue subscriptions tied to workspace membership."""

import sqlalchemy as sa
from alembic import op

revision = "140_issue_subscriptions"
down_revision = "130_channel_read_cursors"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "issue_subscriptions",
        sa.Column(
            "issue_id",
            sa.String(36),
            sa.ForeignKey("issues.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("user_id", sa.String(36), primary_key=True),
        sa.Column("workspace_id", sa.String(36), nullable=False),
        sa.ForeignKeyConstraint(
            ["workspace_id", "user_id"],
            ["memberships.workspace_id", "memberships.user_id"],
            ondelete="CASCADE",
        ),
    )


def downgrade():
    op.drop_table("issue_subscriptions")
