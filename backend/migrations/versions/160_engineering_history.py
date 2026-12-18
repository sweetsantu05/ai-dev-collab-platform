"""Capture engineering transitions without backfilling invented history."""

import sqlalchemy as sa
from alembic import op

revision = "160_engineering_history"
down_revision = "150_repository_index_jobs"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("issues", sa.Column("cycle_started_at", sa.DateTime(), nullable=True))
    op.create_table(
        "engineering_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "workspace_id",
            sa.String(36),
            sa.ForeignKey("workspaces.id"),
            nullable=False,
        ),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id")),
        sa.Column("entity_id", sa.String(36), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("previous", sa.String(24)),
        sa.Column("state", sa.String(24), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("duration_seconds", sa.Float()),
        sa.Column("measures", sa.JSON(), nullable=False),
    )
    op.create_index(
        "ix_engineering_events_period",
        "engineering_events",
        ["workspace_id", "kind", "occurred_at"],
    )


def downgrade():
    op.drop_table("engineering_events")
    op.drop_column("issues", "cycle_started_at")
