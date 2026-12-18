"""Associate knowledge with projects and retain immutable revision snapshots."""

import sqlalchemy as sa
from alembic import op

revision = "100_knowledge_revisions"
down_revision = "090_tool_previews"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("knowledge_documents") as batch:
        batch.add_column(sa.Column("project_id", sa.String(36), nullable=True))
        batch.create_foreign_key(
            "fk_knowledge_project",
            "projects",
            ["project_id"],
            ["id"],
            ondelete="SET NULL",
        )
    op.create_table(
        "knowledge_revisions",
        sa.Column(
            "document_id",
            sa.String(36),
            sa.ForeignKey("knowledge_documents.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("version", sa.Integer(), primary_key=True),
        sa.Column(
            "editor_id",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("editor_name", sa.String(100), nullable=False),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("tags", sa.JSON(), nullable=False),
        sa.Column("archived", sa.Boolean(), nullable=False),
        sa.Column("project_id", sa.String(36), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
    )
    # Only the currently retained revision is recoverable for existing documents.
    # Do not invent historical versions that were never persisted.
    op.execute(
        sa.text("""INSERT INTO knowledge_revisions
        (document_id,version,editor_id,editor_name,title,body,tags,archived,project_id,recorded_at)
        SELECT d.id,d.version,d.user_id,u.name,d.title,d.body,d.tags,d.archived,d.project_id,d.updated_at
        FROM knowledge_documents d JOIN users u ON u.id=d.user_id""")
    )


def downgrade():
    op.drop_table("knowledge_revisions")
    with op.batch_alter_table("knowledge_documents") as batch:
        batch.drop_constraint("fk_knowledge_project", type_="foreignkey")
        batch.drop_column("project_id")
