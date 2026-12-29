"""PR drafts use only authorized, bounded fixture changes."""

from app import intel, pr_intelligence


def connected(client, alice, workspace_id):
    base = f"/api/v1/workspaces/{workspace_id}/github"
    row = client.post(base, headers=alice["headers"],
                      json={"mode": "fixture", "slug": "example/compass"})
    assert row.status_code == 201
    return base + "/" + row.json()["id"] + "/pulls/1/analysis"


def test_fixture_pr_analysis_cites_authorized_patch(client, alice, workspace_id):
    path = connected(client, alice, workspace_id)
    assert client.post(path).status_code == 401
    result = client.post(path, headers=alice["headers"], json={})
    assert result.status_code == 200, result.text
    body = result.json()
    assert body["mode"] == "demo"
    assert body["citations"] == [{"number": 1, "source_id": body["sources"][0]["id"],
                                   "kind": "pull_request_file"}]
    assert body["sources"][0]["path"] == "routes.py"
    assert body["test_suggestions"] and body["limited_files"] is False
    assert "Draft analysis" in body["disclaimer"]
    other = client.post("/api/v1/workspaces", headers=alice["headers"],
                        json={"name": "Other workspace"}).json()["id"]
    foreign = path.replace(workspace_id, other)
    assert client.post(foreign, headers=alice["headers"], json={}).status_code == 404


def test_external_pr_analysis_requires_consent_and_valid_citation(
    client, alice, workspace_id, monkeypatch
):
    path = connected(client, alice, workspace_id)
    calls = []

    class External:
        name = "openai"

        def answer(self, question, sources, history):
            calls.append((question, sources))
            return "Unsupported reference [9]"

        def review(self, language, code, context):
            raise AssertionError("Review must not run after invalid citation")

    monkeypatch.setattr(intel, "provider", lambda: External())
    assert client.post(path, headers=alice["headers"], json={}).status_code == 422
    assert not calls
    invalid = client.post(path, headers=alice["headers"], json={"allow_external": True})
    assert invalid.status_code == 502
    assert len(calls) == 1


def test_likely_secret_prevents_external_processing(client, alice, workspace_id, monkeypatch):
    path = connected(client, alice, workspace_id)
    original = pr_intelligence.pull

    def changed(workspace, cid, number, db, user):
        result = original(workspace, cid, number, db, user)
        result["files"][0]["patch"] = "+OPENAI_API_KEY=sk-synthetic-private-value"
        return result

    class External:
        name = "openai"

        def answer(self, question, sources, history):
            raise AssertionError("Secret must never reach provider")

    monkeypatch.setattr(pr_intelligence, "pull", changed)
    monkeypatch.setattr(intel, "provider", lambda: External())
    assert client.post(path, headers=alice["headers"],
                       json={"allow_external": True}).status_code == 422


def test_demo_review_finding_is_grounded_in_changed_line(client, alice, workspace_id, monkeypatch):
    path = connected(client, alice, workspace_id)
    original = pr_intelligence.pull

    def changed(workspace, cid, number, db, user):
        result = original(workspace, cid, number, db, user)
        result["files"][0]["patch"] = "+except:\n+    pass"
        return result

    monkeypatch.setattr(pr_intelligence, "pull", changed)
    response = client.post(path, headers=alice["headers"], json={})
    assert response.status_code == 200
    finding = response.json()["draft_findings"][0]
    assert finding["path"] == "routes.py"
    assert finding["evidence"] == "except:"
    assert finding["source_id"] == response.json()["sources"][0]["id"]
