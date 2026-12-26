import math

import pytest
from fastapi import HTTPException

from app.embeddings import embed, hybrid_search, vector_search


def test_demo_vectors_are_deterministic_normalized_and_explicit(monkeypatch):
    monkeypatch.setenv("EMBEDDING_PROVIDER", "demo")
    vectors = embed(["route normalization", "route normalization"])
    assert vectors[0] == vectors[1]
    assert len(vectors[0]) == 64
    assert math.isclose(sum(value * value for value in vectors[0]), 1)


def test_external_embedding_requires_consent_before_network(monkeypatch):
    monkeypatch.setenv("EMBEDDING_PROVIDER", "openai")
    with pytest.raises(HTTPException) as denied:
        embed(["private source"])
    assert denied.value.status_code == 422
    with pytest.raises(HTTPException) as denied:
        embed(["token = 'synthetic-sensitive-value'"], True)
    assert denied.value.status_code == 422


def test_sqlite_vector_route_reports_missing_capability(client, alice, workspace_id):
    response = client.post(
        f"/api/v1/workspaces/{workspace_id}/github/vector-search",
        headers=alice["headers"],
        json={"query": "route"},
    )
    assert response.status_code == 503
    assert "PostgreSQL" in response.json()["detail"]


def test_empty_project_vectors_do_not_call_embedding_provider(
    client, alice, workspace_id, session_factory, monkeypatch
):
    project = client.post(
        f"/api/v1/workspaces/{workspace_id}/projects",
        headers=alice["headers"],
        json={"name": "Empty", "key": "EMPTY"},
    ).json()["id"]
    monkeypatch.setattr("app.embeddings.require_postgres", lambda _: None)

    def unexpected(*args, **kwargs):
        raise AssertionError("Empty project should not call the provider")

    monkeypatch.setattr("app.embeddings.embed", unexpected)
    with session_factory() as db:
        result = vector_search(db, workspace_id, "deployment", True, project_id=project)
    assert result["sources"] == []


def test_hybrid_merges_scoped_ranks_without_duplicate_sources(monkeypatch):
    calls = []

    def keyword(db, workspace_id, query, k, **scope):
        calls.append(("keyword", workspace_id, query, k, scope))
        return [
            {"kind": "source", "id": "a", "title": "alpha"},
            {"kind": "source", "id": "b", "title": "beta"},
        ]

    def vectors(db, workspace_id, query, consent, **scope):
        calls.append(("vector", workspace_id, query, consent, scope))
        return {
            "mode": "deterministic_test_vectors",
            "provider": "demo",
            "sources": [
                {"kind": "source", "id": "b", "similarity": 0.9},
                {"kind": "source", "id": "c", "similarity": 0.7},
            ],
        }

    monkeypatch.setattr("app.embeddings.retrieve", keyword)
    monkeypatch.setattr("app.embeddings.vector_search", vectors)
    result = hybrid_search(
        None,
        "workspace",
        "route",
        False,
        project_id="project",
        repository_id="repository",
    )
    assert result["mode"] == "hybrid"
    assert [row["id"] for row in result["sources"]] == ["b", "a", "c"]
    assert result["sources"][0]["title"] == "beta"
    assert result["sources"][0]["similarity"] == 0.9
    assert calls == [
        (
            "keyword",
            "workspace",
            "route",
            10,
            {"project_id": "project", "repository_id": "repository"},
        ),
        (
            "vector",
            "workspace",
            "route",
            False,
            {"project_id": "project", "repository_id": "repository"},
        ),
    ]
