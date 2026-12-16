from app.auth import Membership, User


def register(client, name):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "name": name,
            "email": f"{name.lower()}@example.org",
            "password": "synthetic notice fixture",
        },
    )
    assert response.status_code == 201
    value = response.json()
    return value["user"]["id"], {"Authorization": "Bearer " + value["access_token"]}


def test_issue_recipient_rules_and_access_changes(
    client, alice, workspace_id, session_factory
):
    bob, bob_headers = register(client, "Bob")
    carol, carol_headers = register(client, "Carol")
    outsider, outsider_headers = register(client, "Outsider")
    with session_factory.begin() as db:
        db.add_all(
            [
                Membership(workspace_id=workspace_id, user_id=bob, role="developer"),
                Membership(workspace_id=workspace_id, user_id=carol, role="viewer"),
            ]
        )
    root = f"/api/v1/workspaces/{workspace_id}"
    headers = alice["headers"]
    project = client.post(
        root + "/projects", headers=headers, json={"name": "Notices", "key": "NOT"}
    ).json()
    issue = client.post(
        root + "/projects/" + project["id"] + "/issues",
        headers=headers,
        json={"title": "Check recipients", "assignee_id": bob},
    ).json()
    path = root + "/projects/" + project["id"] + "/issues/" + issue["id"]
    destination = f"/projects/{project['id']}?tab=Issues&issue={issue['id']}"

    def notices(actor):
        response = client.get(root + "/notifications", headers=actor)
        assert response.status_code == 200
        return response.json()

    assert [(n["kind"], n["destination"]) for n in notices(bob_headers)["items"]] == [
        ("issue.assigned", destination)
    ]
    assert (
        client.get(root + "/notifications", headers=outsider_headers).status_code == 404
    )
    assert (
        client.put(path + "/subscription", headers=outsider_headers).status_code == 404
    )
    for _ in range(2):
        assert client.put(path + "/subscription", headers=carol_headers).json() == {
            "subscribed": True
        }
    changed = client.patch(
        path,
        headers=headers,
        json={"version": issue["version"], "assignee_id": carol, "status": "todo"},
    )
    assert changed.status_code == 200
    assert (
        client.patch(
            path,
            headers=headers,
            json={"version": issue["version"], "assignee_id": bob},
        ).status_code
        == 409
    )
    assert {n["kind"] for n in notices(carol_headers)["items"]} == {
        "issue.assigned",
        "issue.status",
    }
    assert notices(bob_headers)["items"][0]["kind"] == "issue.unassigned"

    bad = client.post(
        path + "/comments",
        headers=bob_headers,
        json={"body": "No external recipients", "mention_ids": [outsider]},
    )
    assert bad.status_code == 422
    assert client.get(path + "/comments", headers=headers).json() == []
    good = client.post(
        path + "/comments",
        headers=bob_headers,
        json={"body": "Ready", "mention_ids": [carol, carol]},
    )
    assert good.status_code == 201
    assert notices(carol_headers)["items"][0]["kind"] == "issue.mentioned"
    assert notices(carol_headers)["unread"] == 3
    assert notices(headers)["items"][0]["kind"] == "issue.commented"
    assert client.delete(path + "/subscription", headers=carol_headers).json() == {
        "subscribed": False
    }
    assert (
        client.put(
            root + "/notifications/preferences",
            headers=carol_headers,
            json={"enabled": False},
        ).status_code
        == 200
    )
    assert (
        client.post(
            path + "/comments", headers=bob_headers, json={"body": "Muted"}
        ).status_code
        == 201
    )
    assert notices(carol_headers)["unread"] == 3
    assert (
        client.patch(
            path,
            headers=headers,
            json={"version": changed.json()["version"], "archived": True},
        ).status_code
        == 200
    )
    assert all(n["destination"] is None for n in notices(carol_headers)["items"])
    with session_factory.begin() as db:
        db.delete(db.get(Membership, (workspace_id, carol)))
    assert client.get(root + "/notifications", headers=carol_headers).status_code == 404


def test_invitation_notice_requires_verified_recipient_and_deduplicates(
    client, alice, workspace_id, session_factory
):
    bob, bob_headers = register(client, "Bob")
    _, outsider_headers = register(client, "Outsider")
    root = f"/api/v1/workspaces/{workspace_id}/invitations"
    data = {"email": "bob@example.org", "role": "developer"}
    first = client.post(root, headers=alice["headers"], json=data)
    second = client.post(root, headers=alice["headers"], json=data)
    assert first.status_code == second.status_code == 201
    assert first.json()["id"] == second.json()["id"]
    assert client.get("/api/v1/invitations", headers=bob_headers).json() == []
    with session_factory.begin() as db:
        db.get(User, bob).verified = True
    assert client.get("/api/v1/invitations", headers=outsider_headers).json() == []
    assert [
        i["id"] for i in client.get("/api/v1/invitations", headers=bob_headers).json()
    ] == [first.json()["id"]]
    assert (
        client.delete(
            root + "/" + first.json()["id"], headers=alice["headers"]
        ).status_code
        == 204
    )
    assert client.get("/api/v1/invitations", headers=bob_headers).json() == []


def test_sprint_and_repository_notice_links_revalidate_targets(
    client, alice, workspace_id, session_factory, monkeypatch
):
    from app import github_routes

    bob, bob_headers = register(client, "Bob")
    with session_factory.begin() as db:
        db.add(Membership(workspace_id=workspace_id, user_id=bob, role="developer"))
    root = f"/api/v1/workspaces/{workspace_id}"
    owner = alice["headers"]
    project = client.post(
        root + "/projects", headers=owner, json={"name": "Delivery", "key": "DEL"}
    ).json()
    project_path = root + "/projects/" + project["id"]
    sprint = client.post(
        project_path + "/sprints",
        headers=owner,
        json={
            "name": "Delivery sprint",
            "start_date": "2030-01-01",
            "end_date": "2030-01-14",
        },
    ).json()
    assert (
        client.post(
            project_path + "/issues",
            headers=owner,
            json={
                "title": "Ship",
                "assignee_id": bob,
                "sprint_id": sprint["id"],
            },
        ).status_code
        == 201
    )
    sprint_path = project_path + "/sprints/" + sprint["id"]
    for status in ("active", "completed"):
        assert (
            client.patch(
                sprint_path, headers=owner, json={"status": status}
            ).status_code
            == 200
        )
    assert (
        client.patch(
            sprint_path, headers=owner, json={"status": "completed"}
        ).status_code
        == 409
    )
    sprint_notices = [
        n
        for n in client.get(root + "/notifications", headers=bob_headers).json()[
            "items"
        ]
        if n["kind"] == "sprint.updated"
    ]
    assert len(sprint_notices) == 2
    assert {n["destination"] for n in sprint_notices} == {
        f"/projects/{project['id']}?tab=Sprints&sprint={sprint['id']}"
    }
    repo = client.post(
        root + "/github",
        headers=owner,
        json={"slug": "example/compass", "mode": "fixture"},
    ).json()
    snapshot = github_routes.load_snapshot("fixture", "example/compass")
    monkeypatch.setattr(
        github_routes, "load_snapshot", lambda *_: {**snapshot, "sync_required": False}
    )
    path = root + "/github/" + repo["id"]
    for _ in range(2):
        assert client.post(path + "/sync", headers=bob_headers).status_code == 200
    repo_notices = [
        n
        for n in client.get(root + "/notifications", headers=owner).json()["items"]
        if n["kind"] == "repository.synced"
    ]
    assert len(repo_notices) == 1
    assert repo_notices[0]["destination"] == "/repositories?repository=" + repo["id"]
    assert client.delete(path, headers=owner).status_code == 204
    assert (
        next(
            n
            for n in client.get(root + "/notifications", headers=owner).json()["items"]
            if n["id"] == repo_notices[0]["id"]
        )["destination"]
        is None
    )
