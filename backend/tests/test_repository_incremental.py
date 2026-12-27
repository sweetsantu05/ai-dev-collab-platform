"""Synthetic revision deltas preserve unchanged source identities."""

import base64
from datetime import UTC, datetime

import pytest
from sqlalchemy import select

from app import embeddings, github_routes
from app.embeddings import ChunkVector
from app.intel_models import SourceChunk


def chunks(db, workspace_id, repository_id):
    return {
        row.path: row
        for row in db.scalars(
            select(SourceChunk).where(
                SourceChunk.workspace_id == workspace_id,
                SourceChunk.repository_id == repository_id,
            )
        )
    }


def test_changed_renamed_and_deleted_sources_publish_atomically(
    db, workspace_id, monkeypatch
):
    monkeypatch.setenv("EMBEDDING_PROVIDER", "demo")
    monkeypatch.setattr(embeddings, "require_postgres", lambda session: None)
    embedded = []

    def embed(texts, allow_external):
        embedded.append(list(texts))
        return [[1.0] + [0.0] * 63 for _ in texts]

    monkeypatch.setattr(embeddings, "embed", embed)
    row = github_routes.Connection(
        workspace_id=workspace_id,
        slug="example/incremental",
        mode="fixture",
        snapshot={},
        synced_at=datetime.now(UTC),
    )
    db.add(row)
    db.flush()
    first = github_routes.SourceFiles(
        {
            "alpha.py": "def alpha():\n    return 1",
            "beta.py": "def beta():\n    return 2",
            "gone.py": "def gone():\n    return 3",
        },
        {"alpha.py": "a" * 40, "beta.py": "b" * 40, "gone.py": "c" * 40},
        {},
    )
    github_routes.publish_index(db, row, "main", "1" * 40, first)
    assert embeddings._embed_repository(db, workspace_id, row.id, False)["chunks"] == 3
    db.commit()
    original = {
        path: chunk.id for path, chunk in chunks(db, workspace_id, row.id).items()
    }
    original_vectors = {
        vector.chunk_id: vector.id for vector in db.scalars(select(ChunkVector))
    }
    assert len(embedded) == 1 and len(embedded[0]) == 3
    assert row.snapshot["indexed_format"] == 3
    assert row.snapshot["indexed_chunks"] == 3

    second = github_routes.SourceFiles(
        {"new.py": "def fresh():\n    return 4"},
        {"alpha.py": "a" * 40, "renamed.py": "b" * 40, "new.py": "d" * 40},
        {"renamed.py": "beta.py"},
    )
    github_routes.publish_index(db, row, "main", "2" * 40, second)
    assert embeddings._embed_repository(db, workspace_id, row.id, False)["chunks"] == 3
    db.commit()
    updated = chunks(db, workspace_id, row.id)
    assert set(updated) == {"alpha.py", "renamed.py", "new.py"}
    assert updated["alpha.py"].id == original["alpha.py"]
    assert updated["renamed.py"].id == original["beta.py"]
    assert updated["new.py"].id not in original.values()
    assert all(chunk.commit_sha == "2" * 40 for chunk in updated.values())
    assert row.snapshot["indexed_chunks"] == 3
    vectors = {vector.chunk_id: vector.id for vector in db.scalars(select(ChunkVector))}
    assert len(vectors) == 3
    assert vectors[original["alpha.py"]] == original_vectors[original["alpha.py"]]
    assert vectors[original["beta.py"]] == original_vectors[original["beta.py"]]
    assert len(embedded) == 2 and len(embedded[1]) == 1

    with pytest.raises(ValueError, match="Incomplete incremental"):
        github_routes.publish_index(
            db,
            row,
            "main",
            "3" * 40,
            github_routes.SourceFiles({}, {"missing.py": "e" * 40}, {}),
        )
    db.rollback()
    assert set(chunks(db, workspace_id, row.id)) == set(updated)


def test_source_reader_reuses_unchanged_and_renamed_blobs(monkeypatch):
    sha = "a" * 40
    calls = []

    def github(slug, route, **params):
        calls.append(route)
        if route.startswith("/commits/"):
            return {"sha": "b" * 40, "commit": {"tree": {"sha": "c" * 40}}}
        if route.startswith("/git/trees/"):
            return {
                "truncated": False,
                "tree": [
                    {"type": "blob", "path": "same.py", "sha": sha, "size": 30},
                    {"type": "blob", "path": "moved.py", "sha": "d" * 40, "size": 30},
                    {"type": "blob", "path": "fresh.py", "sha": "e" * 40, "size": 30},
                ],
            }
        assert route == "/git/blobs/" + "e" * 40
        body = b"def fresh():\n    return 5"
        return {
            "encoding": "base64",
            "size": len(body),
            "content": base64.b64encode(body).decode(),
        }

    monkeypatch.setattr(github_routes, "github", github)
    row = github_routes.Connection(
        slug="example/incremental",
        mode="public",
        snapshot={
            "indexed_format": 3,
            "indexed_branch": "main",
            "indexed_manifest": {
                "same.py": sha,
                "old.py": "d" * 40,
            },
        },
    )
    commit, files = github_routes.source_snapshot(row, "main")
    assert commit == "b" * 40
    assert files == {"fresh.py": "def fresh():\n    return 5"}
    assert files.manifest == {
        "same.py": sha,
        "moved.py": "d" * 40,
        "fresh.py": "e" * 40,
    }
    assert files.renames == {"moved.py": "old.py"}
    assert len(calls) == 3


def test_changed_file_reuses_unchanged_chunk_vector(db, workspace_id, monkeypatch):
    monkeypatch.setenv("EMBEDDING_PROVIDER", "demo")
    monkeypatch.setattr(embeddings, "require_postgres", lambda session: None)
    calls = []

    def embed(texts, allow_external):
        calls.append(list(texts))
        return [[1.0] + [0.0] * 63 for _ in texts]

    monkeypatch.setattr(embeddings, "embed", embed)
    row = github_routes.Connection(
        workspace_id=workspace_id,
        slug="example/chunks",
        mode="fixture",
        snapshot={},
        synced_at=datetime.now(UTC),
    )
    db.add(row)
    db.flush()
    first = "def stable():\n    return 1\nclass Changing:\n    value = 2"
    second = "def stable():\n    return 1\nclass Changing:\n    value = 3"
    github_routes.publish_index(
        db,
        row,
        "main",
        "1" * 40,
        github_routes.SourceFiles({"module.py": first}, {"module.py": "a" * 40}, {}),
    )
    embeddings._embed_repository(db, workspace_id, row.id, False)
    db.commit()
    before = list(
        db.scalars(
            select(SourceChunk)
            .where(SourceChunk.repository_id == row.id)
            .order_by(SourceChunk.first_line)
        )
    )
    stable_vector = db.scalar(
        select(ChunkVector).where(ChunkVector.chunk_id == before[0].id)
    )
    assert len(before) == 2 and stable_vector is not None
    vector_id = stable_vector.id

    github_routes.publish_index(
        db,
        row,
        "main",
        "2" * 40,
        github_routes.SourceFiles({"module.py": second}, {"module.py": "b" * 40}, {}),
    )
    embeddings._embed_repository(db, workspace_id, row.id, False)
    db.commit()
    after = list(
        db.scalars(
            select(SourceChunk)
            .where(SourceChunk.repository_id == row.id)
            .order_by(SourceChunk.first_line)
        )
    )
    assert len(after) == 2
    assert after[0].id == before[0].id
    assert after[1].id != before[1].id
    assert (
        db.scalar(select(ChunkVector.id).where(ChunkVector.chunk_id == after[0].id))
        == vector_id
    )
    assert [len(batch) for batch in calls] == [2, 1]
    embeddings._embed_repository(db, workspace_id, row.id, False)
    assert [len(batch) for batch in calls] == [2, 1]
