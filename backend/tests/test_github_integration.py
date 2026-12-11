import hashlib
import hmac
import json
from uuid import uuid4

from sqlalchemy import func, select

from app import github_routes
from app.auth import Membership

SECRET = "synthetic-webhook-test-secret-32-characters"


def test_signed_webhook_verification_replays_and_scope(
    client, alice, workspace_id, db, monkeypatch
):
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", SECRET)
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

    payload = {"repository": {"full_name": "example/repository"}}
    assert send(payload, valid=False).status_code == 401
    assert send({"repository": {"full_name": "other/repository"}}).status_code == 403
    assert send(payload).json() == {"accepted": True, "sync_required": True}
    assert send(payload).json() == {"duplicate": True}
    assert send(payload, str(uuid4())).json() == {"duplicate": True}
    assert send({**payload, "ref": "different"}).status_code == 409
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

    def fake(slug, path, **params):
        if path == "":
            return {
                "private": True,
                "default_branch": "main",
                "description": "Private fixture",
            }
        return []

    monkeypatch.setattr(github_routes, "github", fake)
    assert client.post(base, headers=alice["headers"], json=body).status_code == 201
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
