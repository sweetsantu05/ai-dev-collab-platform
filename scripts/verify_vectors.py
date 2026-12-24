"""Exercise actual pgvector through the explicitly configured deterministic provider."""

import os
import time
from uuid import uuid4

import httpx
from app import auth  # noqa: F401 -- identity metadata
from app.db import SessionLocal
from app.embeddings import ChunkVector
from sqlalchemy import func, select, update

with httpx.Client(
    base_url=os.getenv("DEVCOLLAB_TEST_BASE_URL", "http://localhost:8000/api/v1"),
    timeout=20,
) as client:
    result = client.post(
        "/auth/register",
        json={
            "name": "Vector fixture",
            "email": f"vector-{uuid4()}@example.org",
            "password": str(uuid4()),
        },
    )
    result.raise_for_status()
    account = result.json()
    client.headers["Authorization"] = "Bearer " + account["access_token"]
    workspace = client.post("/workspaces", json={"name": "Vector test"})
    workspace.raise_for_status()
    wid = workspace.json()["id"]
    base = f"/workspaces/{wid}/github"
    connected = client.post(base, json={"mode": "fixture", "slug": "example/compass"})
    connected.raise_for_status()
    cid = connected.json()["id"]
    client.post(base + "/" + cid + "/index", json={"branch": "main"}).raise_for_status()
    embedded = client.post(base + "/" + cid + "/embeddings", json={})
    embedded.raise_for_status()
    assert embedded.json()["provider"] == "demo" and embedded.json()["dimensions"] == 64
    matches = client.post(
        base + "/vector-search", json={"query": "route normalization"}
    )
    matches.raise_for_status()
    assert matches.json()["mode"] == "deterministic_test_vectors"
    assert matches.json()["sources"][0]["title"] == "README.md"
    grounded = client.post(
        f"/workspaces/{wid}/intel/ask",
        json={"question": "route normalization", "retrieval_mode": "vector"},
    )
    grounded.raise_for_status()
    message = grounded.json()["messages"][0]
    assert message["retrieval_mode"] == "deterministic_test_vectors"
    assert message["sources"][0]["title"] == "README.md"
    projects = []
    for key in ("VECTA", "VECTB"):
        created = client.post(
            f"/workspaces/{wid}/projects", json={"name": key, "key": key}
        )
        created.raise_for_status()
        projects.append(created.json()["id"])
    project_repo = f"/workspaces/{wid}/projects/{projects[0]}/repositories/{cid}"
    client.put(project_repo).raise_for_status()
    linked = client.post(
        f"/workspaces/{wid}/intel/ask",
        json={"question": "route normalization", "retrieval_mode": "hybrid",
              "project_id": projects[0]},
    )
    linked.raise_for_status()
    assert linked.json()["messages"][0]["retrieval_mode"] == "hybrid"
    assert linked.json()["messages"][0]["sources"][0]["title"] == "README.md"
    unlinked_project = client.post(
        f"/workspaces/{wid}/intel/ask",
        json={"question": "route normalization", "retrieval_mode": "hybrid",
              "project_id": projects[1]},
    )
    unlinked_project.raise_for_status()
    assert unlinked_project.json()["messages"][0]["sources"] == []
    client.delete(project_repo).raise_for_status()
    after_unlink = client.post(
        f"/workspaces/{wid}/intel/ask",
        json={"question": "route normalization", "retrieval_mode": "hybrid",
              "project_id": projects[0]},
    )
    after_unlink.raise_for_status()
    assert after_unlink.json()["messages"][0]["sources"] == []
    with SessionLocal.begin() as db:
        count = db.scalar(
            select(func.count())
            .select_from(ChunkVector)
            .where(ChunkVector.workspace_id == wid)
        )
        assert count == 2
        db.execute(
            update(ChunkVector)
            .where(ChunkVector.workspace_id == wid)
            .values(model="incompatible-model")
        )
    assert (
        client.post(
            base + "/vector-search", json={"query": "route normalization"}
        ).json()["sources"]
        == []
    )
    with SessionLocal.begin() as db:
        db.execute(
            update(ChunkVector)
            .where(ChunkVector.workspace_id == wid)
            .values(model="hash-bag-of-words-v1")
        )
    other = client.post("/workspaces", json={"name": "Other vector scope"}).json()["id"]
    assert (
        client.post(
            f"/workspaces/{other}/github/vector-search",
            json={"query": "route normalization"},
        ).json()["sources"]
        == []
    )
    wrong_scope = client.post(f"/workspaces/{other}/github/{cid}/embeddings", json={})
    assert wrong_scope.status_code == 404
    repository = base + "/" + cid
    requested = client.post(
        repository + "/index-jobs", json={"branch": "docs", "request_key": str(uuid4())}
    )
    requested.raise_for_status()
    for _ in range(40):
        pending = client.get(repository + "/index-jobs/latest")
        pending.raise_for_status()
        job = pending.json()
        if job["status"] not in {"queued", "running"}:
            break
        time.sleep(0.5)
    assert job["id"] == requested.json()["id"] and job["status"] == "succeeded"
    assert (
        client.post(
            base + "/vector-search", json={"query": "route normalization"}
        ).json()["sources"]
        == []
    )
    with SessionLocal() as db:
        assert (
            db.scalar(
                select(func.count())
                .select_from(ChunkVector)
                .where(ChunkVector.workspace_id == wid)
            )
            == 0
        )
    client.post(repository + "/embeddings", json={}).raise_for_status()
    replacement = client.post(
        base + "/vector-search", json={"query": "route normalization"}
    )
    replacement.raise_for_status()
    assert replacement.json()["sources"][0]["branch"] == "docs"
    client.delete(base + "/" + cid).raise_for_status()
    with SessionLocal() as db:
        assert (
            db.scalar(
                select(func.count())
                .select_from(ChunkVector)
                .where(ChunkVector.workspace_id == wid)
            )
            == 0
        )
    print(
        "PASS: actual pgvector distance, hybrid project scope, model separation, tenant scope and cascading cleanup (test embeddings)"
    )
