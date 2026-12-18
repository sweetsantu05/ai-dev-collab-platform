"""Rehearse a private backup/restore of an explicitly isolated test Compose database.

Never restores over the source database. Only the random rehearsal DB is dropped.
"""

import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
from uuid import uuid4

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--project", required=True)
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
compose = ["docker", "compose", "--project-name", args.project]


def run(service, *command, **kwargs):
    return subprocess.run(
        compose + ["exec", "-T", service, *command],
        cwd=root,
        check=True,
        stderr=subprocess.PIPE,
        **kwargs,
    )


# Refuse a production or ordinary development database before reading any data.
mode = run(
    "backend",
    "python",
    "-c",
    "import os; print(os.environ.get('APP_ENV','development'))",
    stdout=subprocess.PIPE,
).stdout.strip()
if mode != b"test":
    raise RuntimeError("Restore rehearsal requires an isolated APP_ENV=test stack")
name = "devcollab_restore_" + uuid4().hex[:24]
summary_sql = """SELECT json_build_object(
 'users',(SELECT count(*) FROM users),
 'issues',(SELECT count(*) FROM issues),
 'vectors',(SELECT count(*) FROM chunk_vectors),
 'version',(SELECT version_num FROM alembic_version),
 'vector_extension',(SELECT extversion FROM pg_extension WHERE extname='vector'))"""


def summary(database):
    return json.loads(
        run(
            "postgres",
            "psql",
            "-U",
            "devcollab",
            "-d",
            database,
            "-tA",
            "-v",
            "ON_ERROR_STOP=1",
            "-c",
            summary_sql,
            stdout=subprocess.PIPE,
        ).stdout
    )


expected = summary("devcollab")
assert expected["vector_extension"], "Source requires the vector extension"
created = False
# The private dump can contain session hashes and source. It is never printed or retained.
with tempfile.TemporaryDirectory(prefix="devcollab-restore-") as folder:
    dump = Path(folder) / "database.dump"
    descriptor = os.open(dump, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "wb") as target:
        run(
            "postgres",
            "pg_dump",
            "-U",
            "devcollab",
            "-Fc",
            "--no-owner",
            "--no-acl",
            "devcollab",
            stdout=target,
        )
    try:
        run("postgres", "createdb", "-U", "devcollab", name, stdout=subprocess.PIPE)
        created = True
        with dump.open("rb") as source:
            run(
                "postgres",
                "pg_restore",
                "-U",
                "devcollab",
                "--no-owner",
                "--no-acl",
                "--exit-on-error",
                "--dbname",
                name,
                stdin=source,
                stdout=subprocess.PIPE,
            )
        actual = summary(name)
        assert actual == expected, "Restored row counts/schema/extension differ"
        print(
            "PASS: private PostgreSQL custom-format backup restored to a disposable database with matching counts, migration and vector extension"
        )
    finally:
        if created:
            run("postgres", "dropdb", "-U", "devcollab", name, stdout=subprocess.PIPE)
