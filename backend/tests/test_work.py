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


def test_reorder_filters_archive_and_readonly_project(client, alice, workspace_id):
    h = alice["headers"]
    root = f"/api/v1/workspaces/{workspace_id}/projects"
    project = client.post(
        root, headers=h, json={"name": "Planning", "key": "PLAN"}
    ).json()
    path = root + "/" + project["id"]
    first = client.post(
        path + "/issues",
        headers=h,
        json={"title": "First", "labels": ["release"], "type": "bug"},
    ).json()
    second = client.post(path + "/issues", headers=h, json={"title": "Second"}).json()
    assert (
        client.patch(
            path + "/issues/" + second["id"],
            headers=h,
            json={"version": second["version"], "position": first["position"] - 1024},
        ).status_code
        == 200
    )
    assert [i["title"] for i in client.get(path + "/issues", headers=h).json()] == [
        "Second",
        "First",
    ]
    assert [
        i["title"]
        for i in client.get(
            path + "/issues", headers=h, params={"label": "release", "type": "bug"}
        ).json()
    ] == ["First"]
    assert (
        client.patch(
            path,
            headers=h,
            json={"start_date": "2026-12-10", "target_date": "2026-12-01"},
        ).status_code
        == 422
    )
    assert client.get(path, headers=h).json()["start_date"] is None
    assert (
        client.patch(
            path, headers=h, json={"name": "Renamed", "description": "Revised"}
        ).status_code
        == 200
    )
    assert (
        client.patch(
            path + "/issues/" + first["id"],
            headers=h,
            json={"version": first["version"], "archived": True},
        ).status_code
        == 200
    )
    assert client.get(path + "/issues/" + first["id"], headers=h).status_code == 404
    assert len(client.get(path + "/issues", headers=h).json()) == 1
    assert client.patch(path, headers=h, json={"status": "archived"}).status_code == 200
    assert (
        client.post(
            path + "/issues", headers=h, json={"title": "Forbidden"}
        ).status_code
        == 409
    )
    assert (
        client.patch(
            path + "/issues/" + second["id"],
            headers=h,
            json={"version": 2, "title": "Forbidden"},
        ).status_code
        == 409
    )
    assert client.get(path, headers=h).json()["name"] == "Renamed"


def test_issue_counts_follow_the_same_filters_and_exclude_archived(
    client, alice, workspace_id
):
    h = alice["headers"]
    root = f"/api/v1/workspaces/{workspace_id}/projects"
    project = client.post(
        root, headers=h, json={"name": "Counts", "key": "CNT"}
    ).json()
    path = root + "/" + project["id"] + "/issues"
    created = []
    for values in [
        {"title": "Documentation task", "status": "todo", "priority": "low", "type": "task", "labels": ["docs"]},
        {"title": "Release bug", "status": "backlog", "priority": "urgent", "type": "bug", "labels": ["release"]},
        {"title": "Release feature", "status": "in_progress", "priority": "urgent", "type": "feature", "labels": ["release"]},
    ]:
        response = client.post(path, headers=h, json=values)
        assert response.status_code == 201, response.text
        created.append(response.json())

    counts_url = path + "/counts"
    assert client.get(counts_url, headers=h).json() == {
        "todo": 1,
        "backlog": 1,
        "in_progress": 1,
    }
    assert client.get(
        counts_url, headers=h, params={"priority": "urgent"}
    ).json() == {"backlog": 1, "in_progress": 1}
    assert client.get(
        counts_url, headers=h, params={"label": "release", "type": "bug"}
    ).json() == {"backlog": 1}
    archived = created[2]
    assert client.patch(
        path + "/" + archived["id"],
        headers=h,
        json={"version": archived["version"], "archived": True},
    ).status_code == 200
    assert client.get(counts_url, headers=h).json() == {"todo": 1, "backlog": 1}

    outsider = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Counts outsider",
            "email": "counts-outsider@example.org",
            "password": "another separate secure password",
        },
    ).json()
    oh = {"Authorization": "Bearer " + outsider["access_token"]}
    assert client.get(counts_url, headers=oh).status_code in {403, 404}
