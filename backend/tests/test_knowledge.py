def test_knowledge_concurrency_grounded_answer_and_conversation_privacy(
    client, alice, workspace_id, db
):
    from app.auth import Membership

    h = alice["headers"]
    base = f"/api/v1/workspaces/{workspace_id}/intel"
    document = client.post(
        base + "/knowledge",
        headers=h,
        json={
            "title": "Deployment guide",
            "body": "Restart deployment with a health check.",
            "tags": ["runbook"],
        },
    )
    assert document.status_code == 201
    doc = document.json()
    update = {
        **{key: doc[key] for key in ("title", "body", "tags")},
        "version": doc["version"],
    }
    assert (
        client.put(
            base + "/knowledge/" + doc["id"],
            headers=h,
            json={**update, "body": "Restart deployment safely."},
        ).status_code
        == 200
    )
    assert (
        client.put(base + "/knowledge/" + doc["id"], headers=h, json=update).status_code
        == 409
    )
    answer = client.post(
        base + "/ask", headers=h, json={"question": "Explain deployment restart"}
    )
    assert answer.status_code == 200, answer.text
    thread = answer.json()
    assert thread["messages"][0]["provider"] == "demo"
    assert thread["messages"][0]["sources"][0]["id"] == doc["id"]
    assert "Restart deployment safely." in thread["messages"][0]["answer"]
    other = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Colleague",
            "email": "colleague@example.org",
            "password": "a private colleague password",
        },
    ).json()
    db.add(
        Membership(
            workspace_id=workspace_id, user_id=other["user"]["id"], role="developer"
        )
    )
    db.commit()
    oh = {"Authorization": "Bearer " + other["access_token"]}
    assert (
        client.get(base + "/conversations/" + thread["id"], headers=oh).status_code
        == 404
    )
    assert (
        client.delete(base + "/conversations/" + thread["id"], headers=oh).status_code
        == 404
    )
    assert (
        client.delete(base + "/conversations/" + thread["id"], headers=h).status_code
        == 204
    )
    assert client.get(base + "/conversations", headers=h).json() == []
    assert (
        client.put(
            base + "/knowledge/" + doc["id"],
            headers=h,
            json={**update, "version": doc["version"] + 1, "archived": True},
        ).status_code
        == 200
    )
    assert (
        client.get(base + "/search", headers=h, params={"q": "deployment"}).json()[
            "sources"
        ]
        == []
    )


def test_document_revisions_are_atomic_scoped_and_excluded_from_retrieval(
    client, alice, workspace_id
):
    h = alice["headers"]
    base = f"/api/v1/workspaces/{workspace_id}/intel"
    original = client.post(
        base + "/knowledge",
        headers=h,
        json={"title": "Runbook", "body": "obsoleteuniqueword backup", "tags": ["old"]},
    ).json()
    path = base + "/knowledge/" + original["id"]
    assert original["author_name"] == "Alice"
    current = client.put(
        path,
        headers=h,
        json={
            "version": 1,
            "title": "Runbook",
            "body": "Current restoration procedure",
            "tags": ["new"],
        },
    )
    assert current.status_code == 200
    stale = client.put(
        path,
        headers=h,
        json={
            "version": 1,
            "title": "Lost update",
            "body": "Must not be retained",
            "tags": [],
        },
    )
    assert stale.status_code == 409
    history = client.get(path + "/history", headers=h).json()
    assert [row["version"] for row in history] == [2, 1]
    assert history[0]["editor_name"] == "Alice"
    assert all("body" not in row for row in history)
    assert (
        client.get(path + "/history/1", headers=h).json()["body"]
        == "obsoleteuniqueword backup"
    )
    assert client.get(path + "/history/3", headers=h).status_code == 404
    assert (
        client.get(path + "/history", headers=h, params={"offset": 1}).json()[0][
            "version"
        ]
        == 1
    )
    sources = client.get(
        base + "/search", headers=h, params={"q": "obsoleteuniqueword"}
    ).json()["sources"]
    assert all("obsoleteuniqueword" not in row["text"] for row in sources)
    other = client.post("/api/v1/workspaces", headers=h, json={"name": "Other"}).json()[
        "id"
    ]
    assert (
        client.get(
            path.replace(workspace_id, other) + "/history", headers=h
        ).status_code
        == 404
    )
    assert (
        client.get(
            path.replace(workspace_id, other) + "/history/1", headers=h
        ).status_code
        == 404
    )
    # Archiving is a new snapshot, not erasure of historical records.
    assert (
        client.put(
            path,
            headers=h,
            json={
                "version": 2,
                "title": "Runbook",
                "body": "Current restoration procedure",
                "tags": ["new"],
                "archived": True,
            },
        ).status_code
        == 200
    )
    assert client.get(path + "/history", headers=h).json()[0]["archived"] is True
    assert client.get(path + "/history/1", headers=h).status_code == 200


def test_knowledge_project_association_checks_tenant_and_archive(
    client, alice, workspace_id
):
    h = alice["headers"]
    root = f"/api/v1/workspaces/{workspace_id}"
    project = client.post(
        root + "/projects", headers=h, json={"name": "Linked", "key": "LINK"}
    ).json()
    document = client.post(
        root + "/intel/knowledge",
        headers=h,
        json={
            "title": "Project guide",
            "body": "Project-scoped context",
            "project_id": project["id"],
        },
    )
    assert document.status_code == 201, document.text
    assert document.json()["project_id"] == project["id"]
    other = client.post("/api/v1/workspaces", headers=h, json={"name": "Other"}).json()[
        "id"
    ]
    assert (
        client.post(
            f"/api/v1/workspaces/{other}/intel/knowledge",
            headers=h,
            json={
                "title": "Cross tenant",
                "body": "Forbidden association",
                "project_id": project["id"],
            },
        ).status_code
        == 404
    )
    assert (
        client.patch(
            root + "/projects/" + project["id"], headers=h, json={"status": "archived"}
        ).status_code
        == 200
    )
    assert (
        client.post(
            root + "/intel/knowledge",
            headers=h,
            json={
                "title": "Archived",
                "body": "Forbidden write",
                "project_id": project["id"],
            },
        ).status_code
        == 409
    )
    # Unlinking a document does not erase its old project association in history.
    path = root + "/intel/knowledge/" + document.json()["id"]
    assert (
        client.put(
            path,
            headers=h,
            json={
                "version": 1,
                "title": "Workspace guide",
                "body": "Unlinked context",
                "project_id": None,
            },
        ).status_code
        == 200
    )
    assert (
        client.get(path + "/history/1", headers=h).json()["project_id"] == project["id"]
    )


def test_viewer_can_read_history_but_cannot_create_revision(
    client, alice, workspace_id, db
):
    from app.auth import Membership

    h = alice["headers"]
    base = f"/api/v1/workspaces/{workspace_id}/intel"
    document = client.post(
        base + "/knowledge", headers=h, json={"title": "Shared", "body": "Read only"}
    ).json()
    other = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Reader",
            "email": "reader@example.org",
            "password": "private reader password",
        },
    ).json()
    db.add(
        Membership(
            workspace_id=workspace_id, user_id=other["user"]["id"], role="viewer"
        )
    )
    db.commit()
    headers = {"Authorization": "Bearer " + other["access_token"]}
    path = base + "/knowledge/" + document["id"]
    assert client.get(path + "/history/1", headers=headers).status_code == 200
    assert (
        client.put(
            path,
            headers=headers,
            json={"version": 1, "title": "Hijacked", "body": "No"},
        ).status_code
        == 403
    )
    assert len(client.get(path + "/history", headers=h).json()) == 1
