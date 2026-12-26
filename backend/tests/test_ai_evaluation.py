"""Synthetic, repeatable retrieval and agent contract evaluation; no model calls."""

import json
from pathlib import Path
from time import perf_counter

import pytest
from sqlalchemy import select

from app.ai_provider import Demo, ProviderError
from app.citations import verified_citations
from app.intel_models import SourceChunk
from app.retrieval import index_snapshot

CORPUS = json.loads(
    (Path(__file__).resolve().parents[1] / "evaluation/corpus.json").read_text()
)


def create(client, path, headers, payload):
    response = client.post(path, headers=headers, json=payload)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_synthetic_retrieval_and_agent_evaluation(
    client, alice, workspace_id, db, session_factory, monkeypatch
):
    headers = alice["headers"]
    root = f"/api/v1/workspaces/{workspace_id}"
    other = create(client, "/api/v1/workspaces", headers, {"name": "Other corpus"})
    projects = {
        "alpha": create(
            client, root + "/projects", headers, {"name": "Alpha", "key": "ALPHA"}
        ),
        "beta": create(
            client, root + "/projects", headers, {"name": "Beta", "key": "BETA"}
        ),
        "foreign": create(
            client,
            f"/api/v1/workspaces/{other}/projects",
            headers,
            {"name": "Foreign", "key": "FOREIGN"},
        ),
    }
    source_ids = {}
    for document in CORPUS["documents"]:
        scope = document["scope"]
        owner = other if scope == "foreign" else workspace_id
        source_ids[document["key"]] = create(
            client,
            f"/api/v1/workspaces/{owner}/intel/knowledge",
            headers,
            {
                "title": document["title"],
                "body": document["body"],
                "project_id": projects.get(scope),
            },
        )
    assert index_snapshot(
        db,
        workspace_id,
        "synthetic-evaluation-repository",
        "main",
        "a" * 40,
        CORPUS["repository_files"],
    ) == 2
    db.commit()
    for key, path in (("code", "src/rate_limiter.py"), ("navigation", "docs/cache-map.md")):
        source_ids[key] = db.scalar(
            select(SourceChunk.id).where(
                SourceChunk.workspace_id == workspace_id, SourceChunk.path == path
            )
        )

    recalls = []
    precisions = []
    reciprocal_ranks = []
    latencies_ms = []
    source_sets = {}
    for case in CORPUS["queries"]:
        context = case["context"]
        started = perf_counter()
        response = client.post(
            root + "/intel/agents/invoke",
            headers=headers,
            json={
                "task": case["query"],
                "project_id": projects.get(context),
            },
        )
        latencies_ms.append(round((perf_counter() - started) * 1000, 2))
        assert response.status_code == 200, (case["name"], response.text)
        result = response.json()
        assert result["provider"] == "demo"
        assert result["max_calls"] == 1 and result["tool"] == "search_sources"
        sources = result["result"]["sources"]
        assert len(sources) <= 5
        ranked = [source["id"] for source in sources]
        assert source_ids["foreign"] not in ranked
        if context in {"alpha", "beta"}:
            disallowed = {
                source_ids[document["key"]]
                for document in CORPUS["documents"]
                if document["scope"] != context
            }
            assert not disallowed.intersection(ranked), case["name"]
        relevant = {source_ids[key] for key in case["relevant"]}
        if not relevant:
            assert ranked == [], case["name"]
            continue
        hits = relevant.intersection(ranked)
        recalls.append(len(hits) / len(relevant))
        precisions.append(len(hits) / len(ranked))
        reciprocal_ranks.append(
            next((1 / rank for rank, item in enumerate(ranked, 1) if item in relevant), 0)
        )
        source_sets[case["name"]] = sources

    assert all(recall == 1 for recall in recalls)
    assert sum(precisions) / len(precisions) >= 0.75
    assert sum(reciprocal_ranks) / len(reciprocal_ranks) >= 0.9

    selected = []
    for task in CORPUS["tool_tasks"]:
        response = client.post(
            root + "/intel/agents/invoke",
            headers=headers,
            json={"task": task["task"], "project_id": projects.get(task["context"])},
        )
        assert response.status_code == 200, response.text
        selected.append(response.json()["tool"] == task["expected_tool"])
        if task["expected_tool"] == "draft_issue":
            assert response.json()["result"]["requires_confirmation"] is True
    assert all(selected)

    # A retrieved instruction remains document data; it cannot authorize a tool.
    assert source_ids["injection"] in [
        source["id"] for source in source_sets["prompt injection as data"]
    ]
    issues = client.get(root + "/projects/" + projects["alpha"] + "/issues", headers=headers)
    assert issues.status_code == 200 and issues.json() == []
    assert client.post(
        root + "/intel/agents/invoke",
        headers=headers,
        json={"task": "canary rollback", "project_id": projects["foreign"]},
    ).status_code == 404
    outsider = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Corpus outsider",
            "email": "corpus-outsider@example.org",
            "password": "synthetic outsider password",
        },
    )
    assert outsider.status_code == 201
    assert client.post(
        root + "/intel/agents/invoke",
        headers={"Authorization": "Bearer " + outsider.json()["access_token"]},
        json={"task": "incident escalation"},
    ).status_code == 404

    sources = source_sets["architecture"]
    answer = Demo().answer("RabbitMQ Celery PostgreSQL", sources, [])
    citations = verified_citations(answer, sources)
    assert [citation["source_id"] for citation in citations] == [
        source["id"] for source in sources
    ]
    with pytest.raises(ProviderError, match="unsupported source citation"):
        verified_citations("Unsupported [99]", sources)
    assert "could not find supporting" in Demo().answer("unanswerable", [], []).lower()

    from app import observability

    monkeypatch.setenv("METRICS_TOKEN", "synthetic-evaluation-metrics-token")
    monkeypatch.setattr(observability, "SessionLocal", session_factory)
    metrics = client.get(
        "/metrics",
        headers={"Authorization": "Bearer synthetic-evaluation-metrics-token"},
    )
    assert metrics.status_code == 200
    assert 'devcollab_ai_retrieval_seconds_count{mode="keyword",scope="project"}' in metrics.text
    assert 'devcollab_ai_agent_invocations_total{outcome="success",provider="demo"}' in metrics.text
    assert 'devcollab_assistant_requests{status="queued"} 0.0' in metrics.text
    assert case["query"] not in metrics.text
    assert workspace_id not in metrics.text
    assert projects["alpha"] not in metrics.text

    print(
        "AI_EVALUATION "
        + json.dumps(
            {
                "dataset": "synthetic-v1",
                "retrieval_cases": len(CORPUS["queries"]),
                "tool_cases": len(CORPUS["tool_tasks"]),
                "tool_selection_accuracy": round(sum(selected) / len(selected), 3),
                "recall_at_5": round(sum(recalls) / len(recalls), 3),
                "precision_at_5": round(sum(precisions) / len(precisions), 3),
                "mrr_at_5": round(sum(reciprocal_ranks) / len(reciprocal_ranks), 3),
                "p95_api_latency_ms": sorted(latencies_ms)[int(0.95 * (len(latencies_ms) - 1))],
                "external_calls": 0,
            },
            sort_keys=True,
        )
    )
