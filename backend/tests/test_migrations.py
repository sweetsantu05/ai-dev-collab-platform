import os
import subprocess
import sys

from sqlalchemy import create_engine, inspect


def test_empty_database_upgrade_downgrade(tmp_path):
    url = f"sqlite:///{tmp_path}/migration.sqlite"
    environment = {**os.environ, "DATABASE_URL": url}
    command = [sys.executable, "-m", "alembic"]
    subprocess.run(command + ["upgrade", "head"], env=environment, check=True)
    engine = create_engine(url)
    assert {"users", "workspaces", "issues", "reviews", "github_connections"} <= set(
        inspect(engine).get_table_names()
    )
    engine.dispose()
    subprocess.run(command + ["downgrade", "base"], env=environment, check=True)
    subprocess.run(command + ["upgrade", "head"], env=environment, check=True)


def test_knowledge_revision_upgrade_preserves_existing_current_snapshot(tmp_path):
    from datetime import UTC, datetime

    from sqlalchemy import MetaData, Table, select

    url = f"sqlite:///{tmp_path}/existing-knowledge.sqlite"
    environment = {**os.environ, "DATABASE_URL": url}
    command = [sys.executable, "-m", "alembic"]
    subprocess.run(
        command + ["upgrade", "090_tool_previews"], env=environment, check=True
    )
    engine = create_engine(url)
    with engine.begin() as connection:
        metadata = MetaData()
        users = Table("users", metadata, autoload_with=connection)
        spaces = Table("workspaces", metadata, autoload_with=connection)
        docs = Table("knowledge_documents", metadata, autoload_with=connection)
        connection.execute(
            users.insert().values(
                id="legacy-user",
                email="legacy@example.org",
                name="Legacy author",
                password_hash="synthetic-not-login",
                verified=False,
            )
        )
        connection.execute(
            spaces.insert().values(id="legacy-workspace", name="Legacy", archived=False)
        )
        connection.execute(
            docs.insert().values(
                id="legacy-doc",
                workspace_id="legacy-workspace",
                user_id="legacy-user",
                title="Existing runbook",
                body="Only the current version is recoverable",
                tags=["legacy"],
                archived=False,
                version=7,
                updated_at=datetime.now(UTC),
            )
        )
    engine.dispose()
    subprocess.run(command + ["upgrade", "head"], env=environment, check=True)
    with engine.connect() as connection:
        revisions = Table("knowledge_revisions", MetaData(), autoload_with=connection)
        rows = connection.execute(select(revisions)).mappings().all()
        assert len(rows) == 1
        assert rows[0]["version"] == 7
        assert rows[0]["editor_name"] == "Legacy author"
        assert rows[0]["tags"] == ["legacy"]
        assert rows[0]["body"] == "Only the current version is recoverable"
    engine.dispose()
