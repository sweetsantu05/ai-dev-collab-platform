"""Persist links to commits and pull requests on connected repositories."""

import sqlalchemy as sa
from alembic import op

revision = "170_issue_repository_references"
down_revision = "160_engineering_history"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "issue_repository_references",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "issue_id",
            sa.String(36),
            sa.ForeignKey("issues.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "repository_id",
            sa.String(36),
            sa.ForeignKey("github_connections.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("kind", sa.String(8), nullable=False),
        sa.Column("reference", sa.String(64), nullable=False),
        sa.UniqueConstraint("issue_id", "repository_id", "kind", "reference"),
    )
    op.create_index(
        "ix_issue_repository_reference_repo",
        "issue_repository_references",
        ["repository_id"],
    )


def downgrade():
    op.drop_table("issue_repository_references")
