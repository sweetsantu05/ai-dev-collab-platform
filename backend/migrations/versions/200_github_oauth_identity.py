"""One-use GitHub authorization state and stable external identity links."""

import sqlalchemy as sa
from alembic import op

revision = "200_github_oauth_identity"
down_revision = "190_project_repositories"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "github_oauth_states",
        sa.Column("state_hash", sa.String(64), primary_key=True),
        sa.Column("cookie_hash", sa.String(64), nullable=False),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_id", sa.String(36), sa.ForeignKey("login_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("verifier", sa.String(128), nullable=False),
        sa.Column("expires", sa.BigInteger(), nullable=False),
    )
    op.create_index("ix_github_oauth_states_expires", "github_oauth_states", ["expires"])
    op.create_table(
        "github_identities",
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("github_user_id", sa.BigInteger(), nullable=False, unique=True),
        sa.Column("login", sa.String(100), nullable=False),
        sa.Column("linked_at", sa.BigInteger(), nullable=False),
    )


def downgrade():
    op.drop_table("github_identities")
    op.drop_index("ix_github_oauth_states_expires", table_name="github_oauth_states")
    op.drop_table("github_oauth_states")
