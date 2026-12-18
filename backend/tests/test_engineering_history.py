from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app import intel, work


def test_reopened_issue_keeps_both_completions_and_independent_cycles(
    client,
    alice,
    workspace_id,
    monkeypatch,
):
    headers = alice["headers"]
    root = f"/api/v1/workspaces/{workspace_id}"
    project = client.post(
        root + "/projects", headers=headers, json={"name": "History", "key": "HIS"}
    ).json()
    issues = root + "/projects/" + project["id"] + "/issues"
    clock = datetime(2026, 1, 30, 22, tzinfo=UTC)
    monkeypatch.setattr(work, "now", lambda: clock)
    issue = client.post(
        issues, headers=headers, json={"title": "Track the cycle"}
    ).json()
    path = issues + "/" + issue["id"]

    def status(value, hours):
        nonlocal issue, clock
        clock += timedelta(hours=hours)
        response = client.patch(
            path, headers=headers, json={"version": issue["version"], "status": value}
        )
        assert response.status_code == 200
        issue = response.json()

    status("in_progress", 1)
    status("done", 4)
    assert (
        client.patch(
            path, headers=headers, json={"version": 1, "status": "backlog"}
        ).status_code
        == 409
    )
    status("todo", 1)
    status("in_progress", 1)
    status("in_progress", 1)
    status("done", 1)
    report = client.get(
        root + "/analytics",
        headers=headers,
        params={
            "start": "2026-01-30",
            "end": "2026-01-31",
            "project_id": project["id"],
        },
    )
    assert report.status_code == 200, report.text
    data = report.json()
    assert data["completed"] == 1  # Existing current-state metric.
    history = data["history"]
    assert history["completions"] == [{"day": "2026-01-31", "count": 2}]
    assert history["cycle_time_samples"] == 2
    assert history["cycle_time_hours"] == 3
    assert history["finding_changes"] is None


def test_sprint_snapshot_keeps_prior_estimate_and_finding_changes_are_events(
    client, alice, workspace_id, session_factory, monkeypatch
):
    headers = alice["headers"]
    root = f"/api/v1/workspaces/{workspace_id}"
    project = client.post(
        root + "/projects", headers=headers, json={"name": "Planning", "key": "PLN"}
    ).json()
    path = root + "/projects/" + project["id"]
    sprint = client.post(
        path + "/sprints",
        headers=headers,
        json={
            "name": "Stored commitments",
            "start_date": "2026-01-01",
            "end_date": "2026-01-10",
        },
    ).json()
    clock = datetime(2026, 1, 5, 10, tzinfo=UTC)
    monkeypatch.setattr(work, "now", lambda: clock)
    for status, estimate in (("done", 3), ("in_progress", 5)):
        assert (
            client.post(
                path + "/issues",
                headers=headers,
                json={
                    "title": status,
                    "status": status,
                    "estimate": estimate,
                    "sprint_id": sprint["id"],
                },
            ).status_code
            == 201
        )
    for state in ("active", "completed"):
        assert (
            client.patch(
                path + "/sprints/" + sprint["id"],
                headers=headers,
                json={"status": state},
            ).status_code
            == 200
        )
    monkeypatch.setenv("INTEL_JOB_MODE", "local")
    monkeypatch.setattr(intel, "SessionLocal", session_factory)
    monkeypatch.setattr(intel, "now", lambda: clock)
    reviews = root + "/intel/reviews"
    review = client.post(
        reviews,
        headers=headers,
        json={
            "language": "python",
            "code": "try:\n    run_check()\nexcept:\n    pass",
            "submission_key": str(uuid4()),
        },
    )
    assert review.status_code == 202
    review_path = reviews + "/" + review.json()["id"]
    for state in ("resolved", "resolved", "open"):
        current = client.get(review_path, headers=headers).json()
        assert (
            client.patch(
                review_path + "/findings/0",
                headers=headers,
                json={"version": current["version"], "status": state},
            ).status_code
            == 200
        )
    res = client.get(
        root + "/analytics",
        headers=headers,
        params={"start": "2026-01-05", "end": "2026-01-05"},
    )
    assert res.status_code == 200, res.text
    history = res.json()["history"]
    assert history["finding_changes"] == {"resolved": 1, "open": 1}
    assert len(history["sprint_snapshots"]) == 1
    assert history["sprint_snapshots"][0]["id"] > 0
    assert [
        {key: value for key, value in row.items() if key != "id"}
        for row in history["sprint_snapshots"]
    ] == [
        {
            "name": "Stored commitments",
            "completed_at": "2026-01-05T10:00:00+00:00",
            "issues": 2,
            "done": 1,
            "estimate": 8,
            "done_estimate": 3,
        }
    ]
    assert history["cycle_time_samples"] == 0
