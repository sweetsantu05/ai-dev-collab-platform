import csv
from datetime import UTC, datetime
from io import StringIO

from app.auth import Membership
from app.work_models import Issue


def test_analytics_are_scoped_and_count_period_boundaries(
    client, alice, workspace_id, session_factory
):
    h = alice["headers"]
    root = f"/api/v1/workspaces/{workspace_id}"
    selected = client.post(
        root + "/projects", headers=h, json={"name": "Selected", "key": "SEL"}
    ).json()
    other = client.post(
        root + "/projects", headers=h, json={"name": "Other", "key": "OTH"}
    ).json()
    issues = root + "/projects/" + selected["id"] + "/issues"
    a = client.post(
        issues, headers=h, json={"title": "Finished", "status": "done"}
    ).json()
    b = client.post(
        issues, headers=h, json={"title": "Outside period", "status": "done"}
    ).json()
    open_issue = client.post(
        issues,
        headers=h,
        json={
            "title": "Open",
            "assignee_id": alice["user"]["id"],
            "due_date": "2020-01-01",
        },
    )
    assert open_issue.status_code == 201
    assert (
        client.post(
            root + "/projects/" + other["id"] + "/issues",
            headers=h,
            json={"title": "Elsewhere"},
        ).status_code
        == 201
    )
    with session_factory.begin() as db:
        first = db.get(Issue, a["id"])
        first.created_at = datetime(2026, 1, 1, 12, tzinfo=UTC)
        first.completed_at = datetime(2026, 1, 2, tzinfo=UTC)
        second = db.get(Issue, b["id"])
        second.created_at = datetime(2026, 1, 1, tzinfo=UTC)
        second.completed_at = datetime(2026, 1, 3, tzinfo=UTC)
    period = {"start": "2026-01-01", "end": "2026-01-02"}
    query = root + "/analytics"
    report = client.get(
        query, headers=h, params={**period, "project_id": selected["id"]}
    )
    assert report.status_code == 200, report.text
    result = report.json()
    assert result["completion"] == [
        {"day": "2026-01-01", "count": 0},
        {"day": "2026-01-02", "count": 1},
    ]
    assert result["lead_time_hours"] == 12
    assert result["completed"] == 1 and result["overdue"] == 1
    assert result["issue_states"] == {"backlog": 1, "done": 2}
    assert result["workload"] == [
        {"id": alice["user"]["id"], "name": "Alice", "count": 1}
    ]
    assert result["intelligence"] is None
    whole = client.get(query, headers=h, params=period).json()
    assert whole["issue_states"] == {"backlog": 2, "done": 2}
    assert whole["intelligence"]["review_states"] == {}
    assert (
        client.get(
            query, headers=h, params={"start": "2025-01-01", "end": "2026-01-02"}
        ).status_code
        == 422
    )
    assert (
        client.get(
            query, headers=h, params={"start": "2026-01-03", "end": "2026-01-02"}
        ).status_code
        == 422
    )


def test_reporting_permissions_and_csv_formula_protection(
    client, alice, workspace_id, session_factory
):
    h = alice["headers"]
    root = f"/api/v1/workspaces/{workspace_id}"
    second = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Read only",
            "email": "analytics-viewer@example.org",
            "password": "synthetic analytics pass",
        },
    ).json()
    viewer = {"Authorization": "Bearer " + second["access_token"]}
    assert client.get(root + "/analytics", headers=viewer).status_code == 404
    with session_factory.begin() as db:
        db.add(
            Membership(
                workspace_id=workspace_id, user_id=second["user"]["id"], role="viewer"
            )
        )
    assert client.get(root + "/analytics", headers=viewer).status_code == 200
    export = root + "/reports/export"
    assert client.get(export, headers=viewer).status_code == 403
    project = client.post(
        root + "/projects", headers=h, json={"name": "+Portfolio", "key": "REP"}
    ).json()
    other = client.post(
        "/api/v1/workspaces", headers=h, json={"name": "Separate tenant"}
    ).json()["id"]
    other_project = client.post(
        f"/api/v1/workspaces/{other}/projects",
        headers=h,
        json={"name": "Separate", "key": "SEP"},
    ).json()
    assert (
        client.get(
            root + "/analytics", headers=h, params={"project_id": other_project["id"]}
        ).status_code
        == 404
    )
    assert (
        client.get(
            export, headers=h, params={"project_id": other_project["id"]}
        ).status_code
        == 404
    )
    title = '=HYPERLINK("https://example.org")'
    created = client.post(
        root + "/projects/" + project["id"] + "/issues",
        headers=h,
        json={"title": title},
    )
    assert created.status_code == 201
    csv_report = client.get(export, headers=h, params={"dataset": "issues"})
    assert csv_report.status_code == 200
    rows = list(csv.DictReader(StringIO(csv_report.text)))
    assert rows[0]["title"] == "'" + title and rows[0]["project"] == "'+Portfolio"
    json_report = client.get(
        export, headers=h, params={"dataset": "issues", "format": "json"}
    )
    assert json_report.status_code == 200
    assert json_report.headers["Cache-Control"] == "no-store"
    assert json_report.json()["items"][0]["title"] == title
