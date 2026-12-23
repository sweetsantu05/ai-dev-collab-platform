"""Allow projects to associate existing workspace repository connections."""

import sqlalchemy as sa
from alembic import op

revision = "190_project_repositories"
down_revision = "180_private_channel_management"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "project_repositories",
        sa.Column(
            "project_id",
            sa.String(36),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "repository_id",
            sa.String(36),
            sa.ForeignKey("github_connections.id", ondelete="CASCADE"),
            primary_key=True,
        ),
    )
    op.create_index(
        "ix_project_repositories_repository_id",
        "project_repositories",
        ["repository_id"],
    )


def downgrade():
    op.drop_table("project_repositories")
