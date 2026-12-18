"""Durable, lease-fenced repository indexing."""

import sqlalchemy as sa
from alembic import op

revision = "150_repository_index_jobs"
down_revision = "140_issue_subscriptions"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "repository_index_jobs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "repository_id",
            sa.String(36),
            sa.ForeignKey("github_connections.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "requester_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False
        ),
        sa.Column("request_key", sa.String(36), nullable=False),
        sa.Column("branch", sa.String(200), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("attempt", sa.Integer(), nullable=False),
        sa.Column("files_processed", sa.Integer(), nullable=False),
        sa.Column("files_total", sa.Integer()),
        sa.Column("error", sa.String(160)),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.Column("dispatch_after", sa.Integer(), nullable=False),
        sa.Column("lease_until", sa.Integer()),
        sa.UniqueConstraint("repository_id", "request_key"),
    )
    op.create_index(
        "ix_repository_index_jobs_repository_id",
        "repository_index_jobs",
        ["repository_id"],
    )
    op.create_index(
        "ix_repository_jobs_dispatch",
        "repository_index_jobs",
        ["status", "dispatch_after"],
    )
    active = sa.text("status IN ('queued','running')")
    op.create_index(
        "ix_repository_jobs_active",
        "repository_index_jobs",
        ["repository_id"],
        unique=True,
        postgresql_where=active,
        sqlite_where=active,
    )


def downgrade():
    op.drop_table("repository_index_jobs")
