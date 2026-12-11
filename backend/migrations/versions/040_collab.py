"""Persistent discussion, notification and presence tables."""

import sqlalchemy as sa
from alembic import op

revision = "040_collab"
down_revision = "030_intel"


def upgrade():
    op.create_table(
        "notice_preferences",
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
        ),
        sa.PrimaryKeyConstraint("workspace_id", "user_id"),
    )
    op.create_table(
        "workspace_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("actor_id", sa.String(length=36), nullable=True),
        sa.Column("kind", sa.String(length=80), nullable=False),
        sa.Column("summary", sa.String(length=256), nullable=False),
        sa.Column("event_key", sa.String(length=200), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["actor_id"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("workspace_id", "event_key"),
    )
    op.create_index(
        "ix_workspace_events_page",
        "workspace_events",
        ["workspace_id", "id"],
        unique=False,
    )
    op.create_table(
        "discussion_channels",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("project_id", sa.String(length=36), nullable=True),
        sa.Column("name", sa.String(length=60), nullable=False),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.id"],
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("workspace_id", "name"),
    )
    op.create_index(
        op.f("ix_discussion_channels_workspace_id"),
        "discussion_channels",
        ["workspace_id"],
        unique=False,
    )
    op.create_table(
        "workspace_notices",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("event_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("seen", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ["event_id"],
            ["workspace_events.id"],
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("event_id", "user_id"),
    )
    op.create_index(
        op.f("ix_workspace_notices_user_id"),
        "workspace_notices",
        ["user_id"],
        unique=False,
    )
    op.create_table(
        "discussion_messages",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("channel_id", sa.String(length=36), nullable=False),
        sa.Column("author_id", sa.String(length=36), nullable=False),
        sa.Column("client_id", sa.String(length=36), nullable=False),
        sa.Column("body", sa.String(length=4000), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("edited", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ["author_id"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["channel_id"],
            ["discussion_channels.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("channel_id", "author_id", "client_id"),
    )
    op.create_index(
        "ix_chat_channel_page",
        "discussion_messages",
        ["channel_id", "id"],
        unique=False,
    )
    op.create_table(
        "discussion_presence",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("channel_id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("until", sa.Integer(), nullable=False),
        sa.Column("typing_until", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["channel_id"],
            ["discussion_channels.id"],
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_discussion_presence_channel_id"),
        "discussion_presence",
        ["channel_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_discussion_presence_until"),
        "discussion_presence",
        ["until"],
        unique=False,
    )


def downgrade():
    op.drop_index(
        op.f("ix_discussion_presence_until"), table_name="discussion_presence"
    )
    op.drop_index(
        op.f("ix_discussion_presence_channel_id"), table_name="discussion_presence"
    )
    op.drop_table("discussion_presence")
    op.drop_index("ix_chat_channel_page", table_name="discussion_messages")
    op.drop_table("discussion_messages")
    op.drop_index(op.f("ix_workspace_notices_user_id"), table_name="workspace_notices")
    op.drop_table("workspace_notices")
    op.drop_index(
        op.f("ix_discussion_channels_workspace_id"), table_name="discussion_channels"
    )
    op.drop_table("discussion_channels")
    op.drop_index("ix_workspace_events_page", table_name="workspace_events")
    op.drop_table("workspace_events")
    op.drop_table("notice_preferences")
