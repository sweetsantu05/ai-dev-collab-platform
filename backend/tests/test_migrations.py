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
