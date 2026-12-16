from uuid import uuid4

from app import intel


def test_durable_demo_review_and_idempotent_submission(
    client, alice, workspace_id, session_factory, monkeypatch
):
    monkeypatch.setattr(intel, "SessionLocal", session_factory)
    monkeypatch.setenv("AI_PROVIDER", "demo")
    monkeypatch.setenv("INTEL_JOB_MODE", "local")
    h = alice["headers"]
    path = f"/api/v1/workspaces/{workspace_id}/intel/reviews"
    body = {
        "code": "try:\n    work()\nexcept:\n    pass",
        "language": "python",
        "submission_key": str(uuid4()),
    }
    submitted = client.post(path, headers=h, json=body)
    assert submitted.status_code == 202, submitted.text
    identifier = submitted.json()["id"]
    result = client.get(path + "/" + identifier, headers=h).json()
    assert result["status"] == "completed"
    assert result["provider"] == "demo"
    assert result["findings"][0]["line"] == 3
    assert client.post(path, headers=h, json=body).json()["id"] == identifier
    assert len(client.get(path, headers=h).json()) == 1
    inbox_path = f"/api/v1/workspaces/{workspace_id}/notifications"
    notices = client.get(inbox_path, headers=h).json()
    assert notices["unread"] == 1
    assert [item["review_id"] for item in notices["items"]] == [identifier]
    conflict = client.post(path, headers=h, json={**body, "code": "different()"})
    assert conflict.status_code == 409
    resolved = client.patch(
        path + "/" + identifier + "/findings/0",
        headers=h,
        json={"version": result["version"], "status": "resolved"},
    )
    assert resolved.status_code == 200, resolved.text
    assert resolved.json()["findings"][0]["status"] == "resolved"
    assert (
        client.patch(
            path + "/" + identifier + "/findings/0",
            headers=h,
            json={"version": result["version"], "status": "open"},
        ).status_code
        == 409
    )
    other = client.post("/api/v1/workspaces", headers=h, json={"name": "Other"}).json()[
        "id"
    ]
    assert (
        client.get(
            path.replace(workspace_id, other) + "/" + identifier, headers=h
        ).status_code
        == 404
    )
    assert (
        client.get(inbox_path.replace(workspace_id, other), headers=h).json()["items"]
        == []
    )
    with session_factory() as db:
        db.delete(db.get(intel.Review, identifier))
        db.commit()
    previous_notice = client.get(inbox_path, headers=h).json()["items"][0]
    assert previous_notice["id"] == notices["items"][0]["id"]
    assert previous_notice["review_id"] is None


def test_broker_failure_is_persisted_and_does_not_report_completion(
    client, alice, workspace_id, monkeypatch
):
    from kombu.exceptions import OperationalError

    monkeypatch.setenv("AI_PROVIDER", "demo")
    monkeypatch.setenv("INTEL_JOB_MODE", "celery")

    def fail(*args, **kwargs):
        raise OperationalError("broker disconnected")

    monkeypatch.setattr(intel.process_review, "apply_async", fail)
    path = f"/api/v1/workspaces/{workspace_id}/intel/reviews"
    response = client.post(
        path,
        headers=alice["headers"],
        json={
            "code": "print('hello')",
            "language": "python",
            "submission_key": str(uuid4()),
        },
    )
    assert response.status_code == 202
    assert response.json()["status"] == "failed"
    detail = client.get(
        path + "/" + response.json()["id"], headers=alice["headers"]
    ).json()
    assert detail["status"] == "failed"
    assert detail["error"] == "Job broker unavailable. Retry with a new submission."
    items = client.get(
        f"/api/v1/workspaces/{workspace_id}/notifications", headers=alice["headers"]
    ).json()["items"]
    assert [(item["kind"], item["review_id"]) for item in items] == [
        ("review.failed", response.json()["id"])
    ]


def test_retry_is_versioned_and_old_worker_cannot_overwrite_new_attempt(
    client, alice, workspace_id, session_factory, monkeypatch
):
    from sqlalchemy import update

    from app.intel_models import Review

    monkeypatch.setattr(intel, "SessionLocal", session_factory)
    monkeypatch.setenv("AI_PROVIDER", "demo")
    monkeypatch.setenv("INTEL_JOB_MODE", "celery")
    monkeypatch.setattr(intel.process_review, "apply_async", lambda **kwargs: None)
    base = f"/api/v1/workspaces/{workspace_id}/intel/reviews"
    h = alice["headers"]
    row = client.post(
        base,
        headers=h,
        json={"language": "python", "code": "pass", "submission_key": str(uuid4())},
    ).json()
    path = base + "/" + row["id"]
    with session_factory() as old_worker:
        old_worker.execute(
            update(Review)
            .where(Review.id == row["id"])
            .values(status="running", version=2)
        )
        old_worker.commit()
        stale = old_worker.get(Review, row["id"])
        assert client.post(path + "/cancel", headers=h).status_code == 200
        cancelled = client.get(path, headers=h).json()
        retried = client.post(
            path + "/retry", headers=h, json={"version": cancelled["version"]}
        )
        assert retried.status_code == 202, retried.text
        # A delayed command from the old running version cannot cancel its retry.
        assert (
            client.post(path + "/cancel", headers=h, json={"version": 2}).status_code
            == 409
        )
        assert client.get(path, headers=h).json()["status"] == "queued"

        assert (
            client.post(
                path + "/retry", headers=h, json={"version": cancelled["version"]}
            ).status_code
            == 409
        )
        with session_factory.begin() as fresh:
            fresh.execute(
                update(Review)
                .where(Review.id == row["id"])
                .values(status="running", version=5)
            )
        intel.close_job(old_worker, stale, "completed", findings=[{"title": "Stale"}])
    result = client.get(path, headers=h).json()
    assert result["status"] == "running"
    assert result["findings"] == []


def test_reconcile_interrupted_worker_and_bound_recovery(
    client, alice, workspace_id, session_factory, monkeypatch
):
    from datetime import timedelta

    import pytest
    from sqlalchemy import update

    from app.ai_provider import Demo
    from app.intel_models import Review, now

    monkeypatch.setattr(intel, "SessionLocal", session_factory)
    monkeypatch.setenv("AI_PROVIDER", "demo")
    monkeypatch.setenv("INTEL_JOB_MODE", "celery")
    published = []
    monkeypatch.setattr(
        intel.process_review,
        "apply_async",
        lambda **kwargs: published.append(kwargs["args"][0]),
    )
    base = f"/api/v1/workspaces/{workspace_id}/intel/reviews"
    response = client.post(
        base,
        headers=alice["headers"],
        json={"language": "python", "code": "pass", "submission_key": str(uuid4())},
    )
    identifier = response.json()["id"]
    original = Demo.review

    def terminate(*args):
        raise SystemExit("simulated worker exit")

    monkeypatch.setattr(Demo, "review", terminate)
    with pytest.raises(SystemExit):
        intel.process_review.run(identifier)
    with session_factory.begin() as db:
        row = db.get(Review, identifier)
        assert row.status == "running"
        row.updated_at = now() - timedelta(minutes=4)
    monkeypatch.setattr(Demo, "review", original)
    assert intel.reconcile_reviews.run() == {"recovered": 1, "failed": 0}
    assert published == [identifier, identifier]
    assert intel.reconcile_reviews.run() == {"recovered": 0, "failed": 0}
    intel.process_review.run(identifier)
    assert (
        client.get(base + "/" + identifier, headers=alice["headers"]).json()["status"]
        == "completed"
    )
    # A permanently interrupted attempt eventually stops automatic retries.
    with session_factory.begin() as db:
        db.execute(
            update(Review)
            .where(Review.id == identifier)
            .values(
                status="running",
                recovery_count=3,
                updated_at=now() - timedelta(minutes=4),
            )
        )
    assert intel.reconcile_reviews.run() == {"recovered": 0, "failed": 1}
    assert (
        client.get(base + "/" + identifier, headers=alice["headers"]).json()["status"]
        == "failed"
    )
