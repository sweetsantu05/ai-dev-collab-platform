"""Signed receipts remain durable until fenced processing finishes."""

import hashlib
import hmac
import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import select

from app import github_routes, webhook_jobs
from app.auth import Membership

SECRET = "synthetic-github-webhook-secret-32-characters"


def test_delivery_queue_dedup_recovery_and_diagnostics(
    client, alice, workspace_id, session_factory, db, monkeypatch
):
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", SECRET)
    monkeypatch.setenv("INTEL_JOB_MODE", "celery")
    monkeypatch.setattr(webhook_jobs, "SessionLocal", session_factory)
    monkeypatch.setattr(webhook_jobs, "dispatch", lambda delivery_id: None)
    monkeypatch.setattr(
        github_routes,
        "load_snapshot",
        lambda mode, slug: {
            "branch": "main",
            "branches": ["main"],
            "commits": [],
            "pulls": [],
        },
    )
    base = f"/api/v1/workspaces/{workspace_id}/github"
    connected = client.post(
        base,
        headers=alice["headers"],
        json={"mode": "public", "slug": "example/repository"},
    ).json()
    endpoint = base + "/webhooks/" + connected["id"]

    def send(event, payload, delivery_id=None):
        body = json.dumps(payload).encode()
        return client.post(
            endpoint,
            content=body,
            headers={
                "X-GitHub-Event": event,
                "X-GitHub-Delivery": delivery_id or str(uuid4()),
                "X-Hub-Signature-256": "sha256="
                + hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest(),
            },
        )

    payload = {
        "repository": {"full_name": "example/repository"},
        "ref": "refs/heads/main",
    }
    delivery_id = str(uuid4())
    assert send("push", payload, delivery_id).json() == {
        "accepted": True,
        "sync_required": True,
    }
    assert send("push", payload, delivery_id).json() == {"duplicate": True}
    assert (
        client.get(base, headers=alice["headers"]).json()[0].get("sync_required")
        is None
    )
    receipt = db.scalar(select(github_routes.WebhookDelivery))
    assert receipt.status == "queued" and receipt.attempt == 0
    diagnostics = client.get(base + "/webhooks/deliveries", headers=alice["headers"])
    assert diagnostics.status_code == 200
    assert diagnostics.json()[0]["status"] == "queued"
    assert "payload" not in diagnostics.text and SECRET not in diagnostics.text

    other = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Viewer",
            "email": "webhook-viewer@example.org",
            "password": "a strong example password",
        },
    ).json()
    viewer = {"Authorization": "Bearer " + other["access_token"]}
    db.add(
        Membership(
            workspace_id=workspace_id, user_id=other["user"]["id"], role="viewer"
        )
    )
    db.commit()
    assert client.get(base + "/webhooks/deliveries", headers=viewer).status_code == 403

    webhook_jobs.process.run(receipt.id)
    assert client.get(base, headers=alice["headers"]).json()[0]["sync_required"] is True
    assert (
        client.get(base + "/webhooks/deliveries", headers=alice["headers"]).json()[0][
            "status"
        ]
        == "succeeded"
    )
    webhook_jobs.process.run(receipt.id)
    db.expire_all()
    assert db.get(github_routes.WebhookDelivery, receipt.id).attempt == 1

    # A newer provider sync makes a delayed delivery harmless.
    assert (
        client.post(
            base + "/" + connected["id"] + "/sync", headers=alice["headers"]
        ).status_code
        == 200
    )
    late_id = str(uuid4())
    assert send("push", {**payload, "after": "b" * 40}, late_id).status_code == 202
    late = db.scalar(
        select(github_routes.WebhookDelivery).where(
            github_routes.WebhookDelivery.delivery_id == late_id
        )
    )
    with session_factory.begin() as session:
        session.get(github_routes.WebhookDelivery, late.id).created_at = datetime.now(
            UTC
        ) - timedelta(days=1)
    webhook_jobs.process.run(late.id)
    assert (
        not client.get(base, headers=alice["headers"])
        .json()[0]
        .get("sync_required", False)
    )

    pr_id = str(uuid4())
    assert (
        send(
            "pull_request",
            {
                "repository": {"full_name": "example/repository"},
                "action": "opened",
                "pull_request": {"number": 12},
            },
            pr_id,
        ).status_code
        == 202
    )
    pr = db.scalar(
        select(github_routes.WebhookDelivery).where(
            github_routes.WebhookDelivery.delivery_id == pr_id
        )
    )
    webhook_jobs.process.run(pr.id)
    assert client.get(base, headers=alice["headers"]).json()[0]["sync_required"] is True
    assert (
        send(
            "pull_request",
            {"repository": {"full_name": "example/repository"}, "action": "opened"},
        ).status_code
        == 422
    )

    deleted_id = str(uuid4())
    assert (
        send(
            "repository",
            {"repository": {"full_name": "example/repository"}, "action": "deleted"},
            deleted_id,
        ).status_code
        == 202
    )
    deleted = db.scalar(
        select(github_routes.WebhookDelivery).where(
            github_routes.WebhookDelivery.delivery_id == deleted_id
        )
    )
    webhook_jobs.process.run(deleted.id)
    assert (
        client.get(base, headers=alice["headers"]).json()[0]["connection_attention"]
        == "deleted"
    )


def test_renamed_event_attention_and_terminal_authorization_failure(
    client, alice, workspace_id, session_factory, db, monkeypatch
):
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", SECRET)
    monkeypatch.setenv("INTEL_JOB_MODE", "celery")
    monkeypatch.setenv("GITHUB_INTEGRATION_TOKEN", "synthetic-token")
    monkeypatch.setenv("GITHUB_ALLOWED_REPOSITORIES", "example/original")
    monkeypatch.setattr(webhook_jobs, "SessionLocal", session_factory)
    monkeypatch.setattr(webhook_jobs, "dispatch", lambda delivery_id: None)
    monkeypatch.setattr(
        github_routes,
        "load_snapshot",
        lambda mode, slug: {
            "branch": "main",
            "branches": ["main"],
            "commits": [],
            "pulls": [],
        },
    )
    base = f"/api/v1/workspaces/{workspace_id}/github"
    connected = client.post(
        base,
        headers=alice["headers"],
        json={"mode": "configured", "slug": "example/original"},
    ).json()
    payload = {
        "action": "renamed",
        "repository": {"full_name": "example/renamed"},
        "changes": {"repository": {"name": {"from": "original"}}},
    }
    body = json.dumps(payload).encode()
    endpoint = base + "/webhooks/" + connected["id"]
    response = client.post(
        endpoint,
        content=body,
        headers={
            "X-GitHub-Event": "repository",
            "X-GitHub-Delivery": str(uuid4()),
            "X-Hub-Signature-256": "sha256="
            + hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest(),
        },
    )
    assert response.status_code == 202
    receipt = db.scalar(select(github_routes.WebhookDelivery))
    monkeypatch.delenv("GITHUB_INTEGRATION_TOKEN")
    webhook_jobs.process.run(receipt.id)
    state = client.get(base + "/webhooks/deliveries", headers=alice["headers"]).json()[
        0
    ]
    assert (
        state["status"] == "failed"
        and state["error"] == "Repository authorization is no longer available"
    )
    assert (
        not client.get(base, headers=alice["headers"])
        .json()[0]
        .get("sync_required", False)
    )

    with session_factory.begin() as session:
        row = session.get(github_routes.WebhookDelivery, receipt.id)
        row.status = "running"
        row.attempt = 3
        row.lease_until = 0
    webhook_jobs.reconcile.run()
    db.expire_all()
    assert db.get(github_routes.WebhookDelivery, receipt.id).status == "failed"

    monkeypatch.setenv("GITHUB_INTEGRATION_TOKEN", "synthetic-token")
    later_payload = {**payload, "marker": "second signed delivery"}
    later_body = json.dumps(later_payload).encode()
    later_id = str(uuid4())
    assert (
        client.post(
            endpoint,
            content=later_body,
            headers={
                "X-GitHub-Event": "repository",
                "X-GitHub-Delivery": later_id,
                "X-Hub-Signature-256": "sha256="
                + hmac.new(SECRET.encode(), later_body, hashlib.sha256).hexdigest(),
            },
        ).status_code
        == 202
    )
    later = db.scalar(
        select(github_routes.WebhookDelivery).where(
            github_routes.WebhookDelivery.delivery_id == later_id
        )
    )
    webhook_jobs.process.run(later.id)
    repository = client.get(base, headers=alice["headers"]).json()[0]
    assert repository["sync_required"] is True
    assert repository["connection_attention"] == "renamed"
