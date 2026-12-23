"""Model-scoped fixed-dimension vector storage."""

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector

revision = "070_chunk_vectors"
down_revision = "060_review_recovery"
branch_labels = None
depends_on = None


def upgrade():
    if op.get_bind().dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table(
        "chunk_vectors",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "workspace_id",
            sa.String(36),
            sa.ForeignKey("workspaces.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "chunk_id",
            sa.String(36),
            sa.ForeignKey("source_chunks.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("provider", sa.String(32), nullable=False),
        sa.Column("model", sa.String(100), nullable=False),
        sa.Column("embedding", Vector(64), nullable=False),
        sa.UniqueConstraint("chunk_id", "provider", "model"),
    )
    op.create_index(
        "ix_vectors_scope", "chunk_vectors", ["workspace_id", "provider", "model"]
    )


def downgrade():
    op.drop_table("chunk_vectors")
