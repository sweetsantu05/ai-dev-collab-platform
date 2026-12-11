"""Exercise persistence and permission boundaries without live network calls."""

import pytest
from pydantic import ValidationError

from app.github_routes import Connect


@pytest.mark.parametrize(
    "slug",
    ["../outside", "team/..", "https://example.org/x", "team/repo?url=other", "a/b/c"],
)
def test_requires_simple_repository_identifier(slug):
    with pytest.raises(ValidationError):
        Connect(mode="public", slug=slug)


def test_connect_inspect_resync_disconnect(client, workspace_id, alice):
    base = f"/api/v1/workspaces/{workspace_id}/github"
    headers = alice["headers"]
    body = {"slug": "example/compass", "mode": "fixture"}
    assert client.get(base).status_code == 401
    connected = client.post(base, json=body, headers=headers)
    assert connected.status_code == 201, connected.text
    cid = connected.json()["id"]
    assert client.post(base, json=body, headers=headers).status_code == 409
    assert client.get(base, headers=headers).json()[0]["slug"] == body["slug"]
    detail = client.get(f"{base}/{cid}/pulls/1", headers=headers).json()
    assert detail["files"][0]["path"] == "routes.py"
    assert (
        client.post(f"{base}/{cid}/sync", headers=headers).json()["commits"]
        == connected.json()["commits"]
    )
    other = client.post(
        "/api/v1/workspaces", headers=headers, json={"name": "Other team"}
    ).json()["id"]
    assert (
        client.delete(
            f"/api/v1/workspaces/{other}/github/{cid}", headers=headers
        ).status_code
        == 404
    )
    assert client.delete(f"{base}/{cid}", headers=headers).status_code == 204
    assert client.get(base, headers=headers).json() == []


def test_fixture_index_reindex_tenant_scope_and_disconnect_cleanup(
    client, alice, workspace_id, db
):
    from sqlalchemy import func, select

    from app.intel_models import SourceChunk

    h = alice["headers"]
    base = f"/api/v1/workspaces/{workspace_id}"
    connected = client.post(
        base + "/github", headers=h, json={"mode": "fixture", "slug": "example/compass"}
    ).json()
    path = base + "/github/" + connected["id"]
    indexed = client.post(path + "/index", headers=h, json={"branch": "main"})
    assert indexed.status_code == 200, indexed.text
    assert indexed.json()["indexed_chunks"] == 2
    result = client.get(
        base + "/intel/search", headers=h, params={"q": "normalization"}
    ).json()
    assert result["sources"][0]["commit"] == "a" * 40
    assert result["sources"][0]["title"] == "README.md"
    assert all(item["title"] != ".env" for item in result["sources"])
    assert (
        client.post(path + "/index", headers=h, json={"branch": "main"}).status_code
        == 200
    )
    assert db.scalar(select(func.count()).select_from(SourceChunk)) == 2
    assert (
        client.post(path + "/index", headers=h, json={"branch": "unknown"}).status_code
        == 404
    )
    assert db.scalar(select(func.count()).select_from(SourceChunk)) == 2
    other = client.post(
        "/api/v1/workspaces", headers=h, json={"name": "Other source scope"}
    ).json()["id"]
    assert (
        client.get(
            f"/api/v1/workspaces/{other}/intel/search",
            headers=h,
            params={"q": "normalization"},
        ).json()["sources"]
        == []
    )
    assert (
        client.post(
            path.replace(workspace_id, other) + "/index",
            headers=h,
            json={"branch": "main"},
        ).status_code
        == 404
    )
    assert client.delete(path, headers=h).status_code == 204
    assert db.scalar(select(func.count()).select_from(SourceChunk)) == 0


def test_public_snapshot_pins_commit_and_excludes_untrusted_paths(monkeypatch):
    import base64

    from app import github_routes

    sha = "a" * 40
    calls = []

    def fake_github(slug, route, **params):
        calls.append(route)
        if route.startswith("/commits/"):
            return {"sha": sha, "commit": {"tree": {"sha": sha}}}
        if route.startswith("/git/trees/"):
            return {
                "truncated": False,
                "tree": [
                    {"type": "blob", "path": ".env", "sha": sha, "size": 10},
                    {"type": "blob", "path": "../outside.py", "sha": sha, "size": 10},
                    {"type": "blob", "path": "src/route.py", "sha": sha, "size": 20},
                ],
            }
        return {
            "encoding": "base64",
            "size": 20,
            "content": base64.b64encode(b"def route(): pass").decode(),
        }

    monkeypatch.setattr(github_routes, "github", fake_github)
    row = github_routes.Connection(slug="example/repository", mode="public")
    commit, files = github_routes.source_snapshot(row, "main")
    assert commit == sha
    assert files == {"src/route.py": "def route(): pass"}
    assert sum(path.startswith("/git/blobs/") for path in calls) == 1
