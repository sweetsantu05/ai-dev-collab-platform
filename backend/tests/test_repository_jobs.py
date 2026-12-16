from uuid import uuid4

import pytest
from kombu.exceptions import OperationalError

from app import repository_jobs as jobs
from app.auth import Membership
from app.github_routes import Connection


@pytest.fixture
def job_repo(client, alice, workspace_id, session_factory, monkeypatch):
    monkeypatch.setattr(jobs, "SessionLocal", session_factory)
    base = f"/api/v1/workspaces/{workspace_id}/github"
    response = client.post(
        base,
        json={"mode": "fixture", "slug": "example/compass"},
        headers=alice["headers"],
    )
    assert response.status_code == 201
    return base + "/" + response.json()["id"]


def submit(client, repo, headers, *, branch="main", key=None):
    response = client.post(
        repo + "/index-jobs",
        headers=headers,
        json={
            "branch": branch,
            "request_key": key or str(uuid4()),
        },
    )
    assert response.status_code == 202, response.text
    return response.json()["id"]


def latest(client, repo, headers):
    result = client.get(repo + "/index-jobs/latest", headers=headers)
    assert result.status_code == 200
    return result.json()


def test_real_fixture_publish_and_idempotency(client, alice, job_repo, monkeypatch):
    monkeypatch.setenv("INTEL_JOB_MODE", "local")
    headers = alice["headers"]
    key = str(uuid4())
    identifier = submit(client, job_repo, headers, key=key)
    assert submit(client, job_repo, headers, key=key) == identifier
    assert (
        client.post(
            job_repo + "/index-jobs",
            headers=headers,
            json={
                "branch": "docs",
                "request_key": key,
            },
        ).status_code
        == 409
    )
    state = latest(client, job_repo, headers)
    assert (state["status"], state["files_processed"], state["files_total"]) == (
        "succeeded",
        2,
        2,
    )
    assert client.get(job_repo, headers=headers).json()["indexed_chunks"] == 2
    assert client.delete(job_repo, headers=headers).status_code == 204
    assert (
        client.get(job_repo + "/index-jobs/latest", headers=headers).status_code == 404
    )


@pytest.mark.parametrize("interruption", ["cancel", "revoke", "disconnect"])
def test_running_job_never_replaces_snapshot_after_interruption(
    client, alice, workspace_id, job_repo, session_factory, monkeypatch, interruption
):
    headers = alice["headers"]
    assert (
        client.post(
            job_repo + "/index", headers=headers, json={"branch": "main"}
        ).status_code
        == 200
    )
    monkeypatch.setenv("INTEL_JOB_MODE", "celery")
    monkeypatch.setattr(jobs, "dispatch", lambda _: None)
    identifier = submit(client, job_repo, headers, branch="docs")
    actual_source = jobs.source_snapshot

    def interrupt(repo, branch, progress):
        snapshot = actual_source(repo, branch, progress)
        if interruption == "cancel":
            response = client.post(
                job_repo + "/index-jobs/" + identifier + "/cancel", headers=headers
            )
            assert response.json()["status"] == "cancelled"
        elif interruption == "revoke":
            with session_factory.begin() as db:
                db.get(Membership, (workspace_id, alice["user"]["id"])).role = "viewer"
        else:
            assert client.delete(job_repo, headers=headers).status_code == 204
        return snapshot

    monkeypatch.setattr(jobs, "source_snapshot", interrupt)
    jobs.run_index.run(identifier)
    if interruption == "disconnect":
        with session_factory() as db:
            assert db.get(jobs.IndexJob, identifier) is None
            assert db.get(Connection, job_repo.rsplit("/", 1)[-1]) is None
    else:
        assert client.get(job_repo, headers=headers).json()["indexed_branch"] == "main"
        assert latest(client, job_repo, headers)["status"] == (
            "cancelled" if interruption == "cancel" else "failed"
        )


def test_broker_outage_duplicate_delivery_and_expired_worker(
    client, alice, job_repo, session_factory, monkeypatch
):
    headers = alice["headers"]
    monkeypatch.setenv("INTEL_JOB_MODE", "celery")

    def unavailable(*args, **kwargs):
        raise OperationalError("synthetic broker outage")

    monkeypatch.setattr(jobs.run_index, "apply_async", unavailable)
    key = str(uuid4())
    identifier = submit(client, job_repo, headers, branch="docs", key=key)
    assert submit(client, job_repo, headers, branch="docs", key=key) == identifier
    assert (
        client.post(
            job_repo + "/index-jobs",
            headers=headers,
            json={
                "branch": "docs",
                "request_key": str(uuid4()),
            },
        ).status_code
        == 409
    )
    assert latest(client, job_repo, headers)["status"] == "queued"
    assert jobs.claim(identifier)[-1] == 1
    assert jobs.claim(identifier) is None
    with session_factory.begin() as db:
        db.get(jobs.IndexJob, identifier).lease_until = 0
    monkeypatch.setattr(jobs, "dispatch", lambda job_id: jobs.run_index.run(job_id))
    jobs.reconcile.run()
    jobs.run_index.run(identifier)  # Duplicate delivery after completion is harmless.
    state = latest(client, job_repo, headers)
    assert state["status"] == "succeeded"
    assert state["attempt"] == 2
    with session_factory() as db:
        from sqlalchemy import select

        assert (
            db.scalar(select(jobs.IndexJob.id).where(*jobs.owned(identifier, 1)))
            is None
        )
