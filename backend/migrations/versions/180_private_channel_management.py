"""Keep private channel management attached to a current explicit grant."""

import sqlalchemy as sa
from alembic import op

revision = "180_private_channel_management"
down_revision = "170_issue_repository_references"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "discussion_channel_access",
        sa.Column("manager", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.execute(
        sa.text("""
        UPDATE discussion_channel_access AS grants SET manager = true
        WHERE EXISTS (
            SELECT 1 FROM discussion_channels AS channels
            JOIN memberships ON memberships.workspace_id = channels.workspace_id
                AND memberships.user_id = channels.creator_id
            WHERE channels.id = grants.channel_id AND channels.private
                AND channels.workspace_id = grants.workspace_id
                AND channels.creator_id = grants.user_id AND memberships.role <> 'viewer'
        )
    """)
    )
    op.create_index(
        "uq_discussion_channel_manager",
        "discussion_channel_access",
        ["channel_id"],
        unique=True,
        postgresql_where=sa.text("manager"),
        sqlite_where=sa.text("manager"),
    )


def downgrade():
    if op.get_bind().scalar(
        sa.text("""
        SELECT count(*) FROM discussion_channels AS channels
        WHERE channels.private AND (
            EXISTS (
                SELECT 1 FROM discussion_channel_access AS grants
                WHERE grants.channel_id = channels.id AND grants.manager
                    AND (channels.creator_id IS NULL OR grants.user_id <> channels.creator_id)
            ) OR EXISTS (
                SELECT 1 FROM discussion_channel_access AS grants
                JOIN memberships ON memberships.workspace_id = grants.workspace_id
                    AND memberships.user_id = grants.user_id
                WHERE grants.channel_id = channels.id AND grants.user_id = channels.creator_id
                    AND memberships.role <> 'viewer' AND NOT grants.manager
            )
        )
    """)
    ):
        raise RuntimeError(
            "Downgrade would change existing private channel management rights"
        )
    op.drop_index(
        "uq_discussion_channel_manager", table_name="discussion_channel_access"
    )
    op.drop_column("discussion_channel_access", "manager")
