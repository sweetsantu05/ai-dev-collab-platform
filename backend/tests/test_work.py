"""Vertical workflow regression including stale writes and tenant boundaries."""


def test_project_issue_lifecycle(client, alice, workspace_id):
    h = alice["headers"]
    base = f"/api/v1/workspaces/{workspace_id}"
    p = client.post(
        base + "/projects", headers=h, json={"name": "Release", "key": "REL"}
    )
    assert p.status_code == 201, p.text
    project = base + "/projects/" + p.json()["id"]
    assert (
        client.post(
            base + "/projects", headers=h, json={"name": "Duplicate", "key": "REL"}
        ).status_code
        == 409
    )
    created = client.post(
        project + "/issues",
        headers=h,
        json={"title": "Deploy", "status": "todo", "assignee_id": alice["user"]["id"]},
    )
    assert created.status_code == 201, created.text
    issue = created.json()
    route = project + "/issues/" + issue["id"]
    assert issue["identifier"] == "REL-1"
    updated = client.patch(
        route, headers=h, json={"version": issue["version"], "status": "in_progress"}
    )
    assert updated.status_code == 200, updated.text
    assert (
        client.patch(
            route, headers=h, json={"version": issue["version"], "title": "Lost edit"}
        ).status_code
        == 409
    )
    assert client.get(route, headers=h).json()["status"] == "in_progress"
    assert (
        client.post(
            route + "/comments", headers=h, json={"body": "Ready for review"}
        ).status_code
        == 201
    )
    assert (
        client.get(route + "/comments", headers=h).json()[0]["body"]
        == "Ready for review"
    )
    other = client.post("/api/v1/workspaces", headers=h, json={"name": "Other"}).json()[
        "id"
    ]
    assert client.get(route.replace(workspace_id, other), headers=h).status_code == 404
    outsider = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Outsider",
            "email": "outside@example.org",
            "password": "a separate secure password",
        },
    ).json()
    oh = {"Authorization": "Bearer " + outsider["access_token"]}
    assert client.get(route, headers=oh).status_code in {403, 404}
    assert client.patch(
        route, headers=oh, json={"version": 2, "status": "done"}
    ).status_code in {403, 404}


def test_sprint_completion_returns_incomplete_issues_to_backlog(
    client, alice, workspace_id
):
    h = alice["headers"]
    base = f"/api/v1/workspaces/{workspace_id}/projects"
    p = client.post(base, headers=h, json={"name": "Sprint lab", "key": "SP"}).json()
    path = base + "/" + p["id"]
    sprint = client.post(
        path + "/sprints",
        headers=h,
        json={
            "name": "Iteration",
            "start_date": "2026-12-01",
            "end_date": "2026-12-15",
        },
    ).json()
    route = path + "/sprints/" + sprint["id"]
    issue = client.post(
        path + "/issues",
        headers=h,
        json={"title": "Unfinished", "status": "todo", "sprint_id": sprint["id"]},
    ).json()
    assert client.patch(route, headers=h, json={"status": "active"}).status_code == 200
    assert (
        client.patch(route, headers=h, json={"status": "completed"}).status_code == 200
    )
    assert (
        client.patch(route, headers=h, json={"status": "completed"}).status_code == 409
    )
    final = client.get(path + "/issues/" + issue["id"], headers=h).json()
    assert final["status"] == "backlog"
    assert final["sprint_id"] is None
    assert final["version"] == issue["version"] + 1
