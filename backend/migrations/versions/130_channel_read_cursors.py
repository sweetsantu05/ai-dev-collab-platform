"""Monotonic per-member/per-channel read watermarks."""

import sqlalchemy as sa
from alembic import op

revision = "130_channel_read_cursors"
down_revision = "120_private_channels"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "discussion_read_cursors",
        sa.Column(
            "channel_id",
            sa.String(36),
            sa.ForeignKey("discussion_channels.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("user_id", sa.String(36), primary_key=True),
        sa.Column("workspace_id", sa.String(36), nullable=False),
        sa.Column("message_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["workspace_id", "user_id"],
            ["memberships.workspace_id", "memberships.user_id"],
            ondelete="CASCADE",
        ),
        sa.CheckConstraint("message_id >= 0", name="ck_read_cursor_nonnegative"),
    )


def downgrade():
    op.drop_table("discussion_read_cursors")
