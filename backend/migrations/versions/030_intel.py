import sqlalchemy as sa
from alembic import op

revision = "030_intel"
down_revision = "020_work"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "ai_conversations",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column(
            "workspace_id",
            sa.String(length=36),
            sa.ForeignKey("workspaces.id", ondelete="CASCADE"),
            primary_key=False,
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=False,
            nullable=False,
        ),
        sa.Column("title", sa.String(length=160), primary_key=False, nullable=False),
        sa.Column("messages", sa.JSON(), primary_key=False, nullable=False),
        sa.Column("version", sa.Integer(), primary_key=False, nullable=False),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), primary_key=False, nullable=False
        ),
    )
    op.create_index(
        "ix_ai_conversations_user_id", "ai_conversations", ["user_id"], unique=False
    )
    op.create_index(
        "ix_ai_conversations_workspace_id",
        "ai_conversations",
        ["workspace_id"],
        unique=False,
    )
    op.create_table(
        "knowledge_documents",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column(
            "workspace_id",
            sa.String(length=36),
            sa.ForeignKey("workspaces.id", ondelete="CASCADE"),
            primary_key=False,
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=False,
            nullable=False,
        ),
        sa.Column("title", sa.String(length=180), primary_key=False, nullable=False),
        sa.Column("body", sa.Text(), primary_key=False, nullable=False),
        sa.Column("tags", sa.JSON(), primary_key=False, nullable=False),
        sa.Column("archived", sa.Boolean(), primary_key=False, nullable=False),
        sa.Column("version", sa.Integer(), primary_key=False, nullable=False),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), primary_key=False, nullable=False
        ),
    )
    op.create_index(
        "ix_knowledge_documents_workspace_id",
        "knowledge_documents",
        ["workspace_id"],
        unique=False,
    )
    op.create_table(
        "reviews",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column(
            "workspace_id",
            sa.String(length=36),
            sa.ForeignKey("workspaces.id", ondelete="CASCADE"),
            primary_key=False,
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=False,
            nullable=False,
        ),
        sa.Column(
            "submission_key", sa.String(length=80), primary_key=False, nullable=False
        ),
        sa.Column("language", sa.String(length=32), primary_key=False, nullable=False),
        sa.Column("code", sa.Text(), primary_key=False, nullable=False),
        sa.Column("context", sa.Text(), primary_key=False, nullable=False),
        sa.Column("provider", sa.String(length=32), primary_key=False, nullable=False),
        sa.Column("status", sa.String(length=24), primary_key=False, nullable=False),
        sa.Column("findings", sa.JSON(), primary_key=False, nullable=False),
        sa.Column("error", sa.Text(), primary_key=False, nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), primary_key=False, nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), primary_key=False, nullable=False
        ),
        sa.Column("version", sa.Integer(), primary_key=False, nullable=False),
        sa.UniqueConstraint("workspace_id", "user_id", "submission_key"),
    )
    op.create_index(
        "ix_reviews_workspace_id", "reviews", ["workspace_id"], unique=False
    )
    op.create_index("ix_reviews_status", "reviews", ["status"], unique=False)
    op.create_table(
        "source_chunks",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column(
            "workspace_id",
            sa.String(length=36),
            sa.ForeignKey("workspaces.id", ondelete="CASCADE"),
            primary_key=False,
            nullable=False,
        ),
        sa.Column(
            "repository_id", sa.String(length=200), primary_key=False, nullable=False
        ),
        sa.Column("branch", sa.String(length=200), primary_key=False, nullable=False),
        sa.Column(
            "commit_sha", sa.String(length=64), primary_key=False, nullable=False
        ),
        sa.Column("path", sa.String(length=500), primary_key=False, nullable=False),
        sa.Column("first_line", sa.Integer(), primary_key=False, nullable=False),
        sa.Column("last_line", sa.Integer(), primary_key=False, nullable=False),
        sa.Column(
            "content_hash", sa.String(length=64), primary_key=False, nullable=False
        ),
        sa.Column("body", sa.Text(), primary_key=False, nullable=False),
        sa.Column(
            "indexed_at", sa.DateTime(timezone=True), primary_key=False, nullable=False
        ),
    )
    op.create_index(
        "ix_chunks_repository",
        "source_chunks",
        ["workspace_id", "repository_id"],
        unique=False,
    )


def downgrade():
    op.drop_table("source_chunks")
    op.drop_table("reviews")
    op.drop_table("knowledge_documents")
    op.drop_table("ai_conversations")
