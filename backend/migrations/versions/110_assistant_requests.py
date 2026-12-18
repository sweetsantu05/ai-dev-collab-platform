"""Persist scoped assistant request identity and fenced stream attempts."""

import sqlalchemy as sa
from alembic import op

revision = "110_assistant_requests"
down_revision = "100_knowledge_revisions"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "assistant_requests",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "workspace_id",
            sa.String(36),
            sa.ForeignKey("workspaces.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("submission_key", sa.String(36), nullable=False),
        sa.Column("fingerprint", sa.String(64), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("attempt", sa.Integer(), nullable=False),
        sa.Column("partial", sa.Text(), nullable=False),
        sa.Column("error", sa.String(200)),
        sa.Column("updated", sa.Integer(), nullable=False),
        sa.Column(
            "conversation_id",
            sa.String(36),
            sa.ForeignKey("ai_conversations.id", ondelete="SET NULL"),
        ),
        sa.UniqueConstraint(
            "workspace_id", "user_id", "submission_key", name="uq_assistant_request_key"
        ),
    )


def downgrade():
    op.drop_table("assistant_requests")
