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
