"""Workspace-scoped read-only repository connections."""

import sqlalchemy as sa
from alembic import op

revision = "050_github"
down_revision = "040_collab"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "github_connections",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "workspace_id",
            sa.String(36),
            sa.ForeignKey("workspaces.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("slug", sa.String(140), nullable=False),
        sa.Column("mode", sa.String(10), nullable=False),
        sa.Column("snapshot", sa.JSON(), nullable=False),
        sa.Column("synced_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("workspace_id", "slug", "mode"),
    )
    op.create_index(
        "ix_github_connections_workspace_id", "github_connections", ["workspace_id"]
    )


def downgrade():
    op.drop_table("github_connections")
