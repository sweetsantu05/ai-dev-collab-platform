"""Explicit private channel grants; scoped activity and notification authorization."""

import sqlalchemy as sa
from alembic import op

revision = "120_private_channels"
down_revision = "110_assistant_requests"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("discussion_channels") as batch:
        batch.add_column(
            sa.Column(
                "private", sa.Boolean(), nullable=False, server_default=sa.false()
            )
        )
        batch.add_column(sa.Column("creator_id", sa.String(36)))
        batch.create_foreign_key("fk_channel_creator", "users", ["creator_id"], ["id"])
    op.create_table(
        "discussion_channel_access",
        sa.Column(
            "channel_id",
            sa.String(36),
            sa.ForeignKey("discussion_channels.id", ondelete="CASCADE"),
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
    with op.batch_alter_table("workspace_events") as batch:
        batch.add_column(sa.Column("channel_id", sa.String(36)))
        batch.create_foreign_key(
            "fk_event_channel", "discussion_channels", ["channel_id"], ["id"]
        )


def downgrade():
    # An older application treats every channel as public. Refuse that unsafe
    # rollback once private content exists, before changing any schema objects.
    if op.get_bind().scalar(
        sa.text("SELECT count(*) FROM discussion_channels WHERE private")
    ):
        raise RuntimeError(
            "Private channels exist; downgrade would expose private content"
        )
    with op.batch_alter_table("workspace_events") as batch:
        batch.drop_constraint("fk_event_channel", type_="foreignkey")
        batch.drop_column("channel_id")
    op.drop_table("discussion_channel_access")
    with op.batch_alter_table("discussion_channels") as batch:
        batch.drop_constraint("fk_channel_creator", type_="foreignkey")
        batch.drop_column("creator_id")
        batch.drop_column("private")
