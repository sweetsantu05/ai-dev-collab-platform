"""Bound automatic recovery of interrupted review attempts."""

import sqlalchemy as sa
from alembic import op

revision = "060_review_recovery"
down_revision = "050_github"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "reviews",
        sa.Column("recovery_count", sa.Integer(), nullable=False, server_default="0"),
    )


def downgrade():
    op.drop_column("reviews", "recovery_count")
