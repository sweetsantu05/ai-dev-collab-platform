"""Source boundaries retain real line references across snapshot replacement."""

from sqlalchemy import select

from app.github_routes import Connection, publish_index
from app.intel_models import SourceChunk
from app.retrieval import chunk_lines


def test_headings_functions_and_long_lines_preserve_locations():
    markdown = "# Intro\nfirst detail\n# Setup\nsecond detail\n"
    assert list(chunk_lines("README.md", markdown)) == [
        (1, 2, "# Intro\nfirst detail"),
        (3, 4, "# Setup\nsecond detail"),
    ]
    code = "def first():\n    return 1\nclass Second:\n    pass\n"
    assert list(chunk_lines("module.py", code)) == [
        (1, 2, "def first():\n    return 1"),
        (3, 4, "class Second:\n    pass"),
    ]
    oversized = "# First\n" + "x" * 6001 + "\n# Later\nvisible"
    assert list(chunk_lines("README.md", oversized)) == [
        (1, 1, "# First"),
        (3, 4, "# Later\nvisible"),
    ]


def test_format_upgrade_replaces_old_snapshot_and_retains_line_ranges(
    client, alice, workspace_id, session_factory
):
    response = client.post(
        f"/api/v1/workspaces/{workspace_id}/github",
        headers=alice["headers"],
        json={"slug": "example/compass", "mode": "fixture"},
    )
    assert response.status_code == 201
    repository_id = response.json()["id"]
    with session_factory.begin() as db:
        repo = db.get(Connection, repository_id)
        repo.snapshot = {
            **repo.snapshot,
            "indexed_format": 1,
            "indexed_commit": "a" * 40,
            "indexed_branch": "main",
        }
        publish_index(
            db,
            repo,
            "main",
            "a" * 40,
            {"README.md": "# Intro\ndeployment overview\n# Run\ndeployment runbook"},
        )
    with session_factory() as db:
        repo = db.get(Connection, repository_id)
        chunks = db.scalars(
            select(SourceChunk)
            .where(SourceChunk.repository_id == repository_id)
            .order_by(SourceChunk.first_line)
        ).all()
        assert repo.snapshot["indexed_format"] == 2
        assert [(c.first_line, c.last_line) for c in chunks] == [(1, 2), (3, 4)]
