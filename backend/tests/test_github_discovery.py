"""Private repository discovery stays manager-scoped and read-only."""

import json
from contextlib import contextmanager

import httpx

from app import github_routes
from app.auth import Membership


def test_discovery_filters_one_page_without_retaining_token(
    client, alice, workspace_id, db, monkeypatch
):
    token = "x" * 32
    calls = []

    @contextmanager
    def stream(method, url, **kwargs):
        calls.append((method, url, kwargs))
        yield httpx.Response(
            200,
            content=json.dumps(
                [
                    {"full_name": "team/private", "description": "Private source", "default_branch": "main", "private": True, "language": "Python", "permissions": {"pull": True}},
                    {"full_name": "team/hidden", "private": True, "permissions": {"pull": False}},
                    {"full_name": "other/public", "private": False, "permissions": {"pull": True}},
                ]
            ).encode(),
        )

    monkeypatch.setattr(github_routes.httpx, "stream", stream)
    base = f"/api/v1/workspaces/{workspace_id}/github"
    body = {"access_token": token, "page": 2, "query": "team"}
    result = client.post(base + "/discover", headers=alice["headers"], json=body)
    assert result.status_code == 200, result.text
    assert result.json() == {
        "items": [{
            "slug": "team/private", "owner": "team", "name": "private",
            "description": "Private source", "default_branch": "main",
            "private": True, "language": "Python",
        }],
        "page": 2,
        "has_more": False,
    }
    assert token not in result.text
    assert calls[0][0:2] == ("GET", "https://api.github.com/user/repos")
    assert calls[0][2]["params"]["page"] == 2
    assert calls[0][2]["follow_redirects"] is False
    assert calls[0][2]["headers"]["Authorization"] == "Bearer " + token
    assert client.get(base, headers=alice["headers"]).json() == []

    other = client.post(
        "/api/v1/auth/register",
        json={"name": "Developer", "email": "discovery-other@example.org", "password": "a strong example password"},
    ).json()
    headers = {"Authorization": "Bearer " + other["access_token"]}
    assert client.post(base + "/discover", headers=headers, json=body).status_code == 404
    db.add(Membership(workspace_id=workspace_id, user_id=other["user"]["id"], role="developer"))
    db.commit()
    assert client.post(base + "/discover", headers=headers, json=body).status_code == 403
    assert len(calls) == 1


def test_discovery_provider_failures_are_bounded(client, alice, workspace_id, monkeypatch):
    base = f"/api/v1/workspaces/{workspace_id}/github/discover"
    body = {"access_token": "x" * 32}

    @contextmanager
    def stream(method, url, **kwargs):
        yield httpx.Response(401, content=b"provider-private-error")

    monkeypatch.setattr(github_routes.httpx, "stream", stream)
    denied = client.post(base, headers=alice["headers"], json=body)
    assert denied.status_code == 403 and "provider-private-error" not in denied.text

    @contextmanager
    def limited(method, url, **kwargs):
        yield httpx.Response(429, headers={"Retry-After": "7"}, content=b"private")

    monkeypatch.setattr(github_routes.httpx, "stream", limited)
    throttled = client.post(base, headers=alice["headers"], json=body)
    assert throttled.status_code == 503 and throttled.headers["Retry-After"] == "7"

    @contextmanager
    def malformed(method, url, **kwargs):
        yield httpx.Response(200, content=b"{" + b"x" * (github_routes.MAX_RESPONSE + 1))

    monkeypatch.setattr(github_routes.httpx, "stream", malformed)
    assert client.post(base, headers=alice["headers"], json=body).status_code == 502
    assert client.post(base, headers=alice["headers"], json={**body, "page": 101}).status_code == 422


def test_synthetic_connection_metadata_is_explicit():
    snapshot = github_routes.load_snapshot("fixture", github_routes.EXAMPLE)
    assert snapshot["visibility"] == "synthetic"
    assert snapshot["language"] == "Python"
