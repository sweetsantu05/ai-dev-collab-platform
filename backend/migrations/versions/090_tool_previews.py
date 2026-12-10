"""Persist user-bound expiring tool previews and confirmation result."""

import sqlalchemy as sa
from alembic import op

revision = "090_tool_previews"
down_revision = "080_github_deliveries"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "tool_previews",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "workspace_id",
            sa.String(36),
            sa.ForeignKey("workspaces.id"),
            nullable=False,
        ),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column(
            "project_id", sa.String(36), sa.ForeignKey("projects.id"), nullable=False
        ),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("expires", sa.Integer(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("issue_id", sa.String(36), sa.ForeignKey("issues.id")),
    )
    op.create_index("ix_tool_previews_workspace_id", "tool_previews", ["workspace_id"])


def downgrade():
    op.drop_table("tool_previews")
