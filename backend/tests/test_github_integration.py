import hashlib
import hmac
import json
from uuid import uuid4

import httpx
from sqlalchemy import func, select

from app import github_routes
from app.auth import Membership

SECRET = "synthetic-webhook-test-secret-32-characters"


def test_signed_webhook_verification_replays_and_scope(
    client, alice, workspace_id, db, session_factory, monkeypatch
):
    from app import webhook_jobs

    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", SECRET)
    monkeypatch.setattr(webhook_jobs, "SessionLocal", session_factory)
    monkeypatch.setattr(
        github_routes,
        "load_snapshot",
        lambda mode, slug: {
            "branch": "main",
            "branches": ["main"],
            "commits": [],
            "pulls": [],
            "description": "",
        },
    )
    base = f"/api/v1/workspaces/{workspace_id}/github"
    connected = client.post(
        base,
        headers=alice["headers"],
        json={"mode": "public", "slug": "example/repository"},
    ).json()
    path = base + "/webhooks/" + connected["id"]
    delivery = str(uuid4())

    def send(payload, delivery_id=delivery, valid=True):
        body = json.dumps(payload).encode()
        signature = (
            "sha256=" + hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()
        )
        return client.post(
            path,
            content=body,
            headers={
                "Content-Type": "application/json",
                "X-GitHub-Event": "push",
                "X-GitHub-Delivery": delivery_id,
                "X-Hub-Signature-256": signature if valid else "invalid",
            },
        )

    payload = {"repository": {"full_name": "example/repository"}, "ref": "refs/heads/main"}
    assert send(payload, valid=False).status_code == 401
    assert send({"repository": {"full_name": "other/repository"}, "ref": "refs/heads/main"}).status_code == 403
    assert send(payload).json() == {"accepted": True, "sync_required": True}
    assert send(payload).json() == {"duplicate": True}
    assert send(payload, str(uuid4())).json() == {"duplicate": True}
    assert send({**payload, "ref": "refs/heads/different"}).status_code == 409
    assert (
        db.scalar(select(func.count()).select_from(github_routes.WebhookDelivery)) == 1
    )
    assert client.get(base, headers=alice["headers"]).json()[0]["sync_required"] is True
    client.post(base + "/" + connected["id"] + "/sync", headers=alice["headers"])
    assert (
        not client.get(base, headers=alice["headers"])
        .json()[0]
        .get("sync_required", False)
    )


def test_configured_repository_requires_manager_token_and_allowlist(
    client, alice, workspace_id, db, monkeypatch
):
    other = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Developer",
            "email": "github-dev@example.org",
            "password": "a secure developer password",
        },
    ).json()
    db.add(
        Membership(
            workspace_id=workspace_id, user_id=other["user"]["id"], role="developer"
        )
    )
    db.commit()
    oh = {"Authorization": "Bearer " + other["access_token"]}
    base = f"/api/v1/workspaces/{workspace_id}/github"
    body = {"mode": "configured", "slug": "example/private"}
    assert client.post(base, headers=oh, json=body).status_code == 403
    assert client.post(base, headers=alice["headers"], json=body).status_code == 503
    monkeypatch.setenv("GITHUB_INTEGRATION_TOKEN", "synthetic-fixture-token")
    monkeypatch.setenv("GITHUB_ALLOWED_REPOSITORIES", "example/private")
    original_read = github_routes.github

    def fake(slug, path, **params):
        if path == "":
            return {
                "private": True,
                "default_branch": "main",
                "description": "Private fixture",
            }
        return []

    monkeypatch.setattr(github_routes, "github", fake)
    connected = client.post(base, headers=alice["headers"], json=body)
    assert connected.status_code == 201
    assert (
        client.post(
            base, headers=alice["headers"], json={**body, "slug": "unapproved/private"}
        ).status_code
        == 503
    )
    assert (
        client.post(
            base,
            headers=alice["headers"],
            json={"mode": "public", "slug": "example/private"},
        ).status_code
        == 403
    )
    monkeypatch.setattr(github_routes, "github", original_read)
    monkeypatch.delenv("GITHUB_INTEGRATION_TOKEN")
    detail = base + "/" + connected.json()["id"] + "/pulls/1"
    assert client.get(detail, headers=alice["headers"]).status_code == 403


def test_snapshot_pagination_is_bounded_and_public_reads_omit_token(monkeypatch):
    observed = []

    def respond(request):
        assert request.url.host == "api.github.com"
        assert "Authorization" not in request.headers
        route = request.url.path.removeprefix("/repos/example/pagination")
        page = int(request.url.params.get("page", "1"))
        observed.append((route, page))
        if route == "":
            return httpx.Response(
                200, json={"private": False, "default_branch": "main"}
            )
        if route == "/branches":
            return httpx.Response(200, json=[{"name": "main"}])
        if route == "/commits":
            count = 20 if page == 1 else 1
            return httpx.Response(
                200,
                json=[
                    {
                        "sha": f"{(page - 1) * 20 + index:040x}",
                        "commit": {"message": "Commit"},
                    }
                    for index in range(count)
                ],
            )
        return httpx.Response(
            200,
            json=[
                {"number": (page - 1) * 20 + index, "title": "Changes", "state": "open"}
                for index in range(1, 21)
            ],
            headers={"Link": '<https://untrusted.example/path>; rel="next"'},
        )

    monkeypatch.setenv("GITHUB_INTEGRATION_TOKEN", "synthetic-fixture-token")
    monkeypatch.setenv("GITHUB_ALLOWED_REPOSITORIES", "example/pagination")
    with httpx.Client(transport=httpx.MockTransport(respond)) as upstream:
        monkeypatch.setattr(github_routes.httpx, "stream", upstream.stream)
        snapshot = github_routes.load_snapshot("public", "example/pagination")
    assert len(snapshot["commits"]) == 21
    assert snapshot["pulls"][-1]["number"] == 60
    assert snapshot["snapshot_limits"] == ["pull requests"]
    assert observed == [
        ("", 1),
        ("/branches", 1),
        ("/commits", 1),
        ("/commits", 2),
        ("/pulls", 1),
        ("/pulls", 2),
        ("/pulls", 3),
    ]


def test_provider_retry_and_throttle_preserve_previous_snapshot(
    client, alice, workspace_id, monkeypatch
):
    responses = iter(
        [
            httpx.Response(502),
            httpx.Response(200, json={"private": False, "default_branch": "main"}),
            httpx.Response(200, json=[]),
            httpx.Response(200, json=[]),
            httpx.Response(429, headers={"Retry-After": "180"}),
        ]
    )
    delays = []
    base = f"/api/v1/workspaces/{workspace_id}/github"
    headers = alice["headers"]
    with httpx.Client(
        transport=httpx.MockTransport(lambda request: next(responses))
    ) as upstream:
        monkeypatch.setattr(github_routes.httpx, "stream", upstream.stream)
        monkeypatch.setattr(github_routes.time, "sleep", delays.append)
        connect = client.post(
            base, headers=headers, json={"mode": "public", "slug": "example/retry"}
        )
        assert connect.status_code == 201
        original = connect.json()
        detail = base + "/" + original["id"]
        sync = client.post(detail + "/sync", headers=headers)
        assert sync.status_code == 503
        assert sync.headers["Retry-After"] == "180"
        assert client.get(detail, headers=headers).json() == original
    assert delays == [0.25]
