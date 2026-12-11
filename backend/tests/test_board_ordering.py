"""Relative server ordering must survive precision exhaustion and stale clients."""

from app.work_models import Issue


def setup_board(client, alice, workspace_id):
    headers = alice["headers"]
    base = f"/api/v1/workspaces/{workspace_id}/projects"
    project = client.post(
        base, headers=headers, json={"name": "Ordering", "key": "ORD"}
    ).json()
    path = base + "/" + project["id"] + "/issues"
    rows = [
        client.post(
            path, headers=headers, json={"title": f"Task {i}", "status": "todo"}
        ).json()
        for i in range(3)
    ]
    return path, headers, rows


def test_move_rebalances_exhausted_positions_atomically(
    client, alice, workspace_id, session_factory
):
    path, h, rows = setup_board(client, alice, workspace_id)
    with session_factory() as db:
        db.get(Issue, rows[0]["id"]).position = 1024
        db.get(Issue, rows[1]["id"]).position = 1024 + 1e-10
        db.commit()
    moved = client.post(
        path + "/" + rows[2]["id"] + "/move",
        headers=h,
        json={"version": 1, "status": "todo", "before_id": rows[1]["id"]},
    )
    assert moved.status_code == 200, moved.text
    result = client.get(path, headers=h).json()
    assert [row["id"] for row in result] == [
        rows[0]["id"],
        rows[2]["id"],
        rows[1]["id"],
    ]
    assert [row["position"] for row in result] == [1024, 2048, 3072]
    assert all(row["version"] == 2 for row in result)
    # Rebalancing invalidates stale edits to neighbors as well as the dragged card.
    assert (
        client.patch(
            path + "/" + rows[0]["id"],
            headers=h,
            json={"version": 1, "title": "Lost edit"},
        ).status_code
        == 409
    )
    assert (
        client.post(
            path + "/" + rows[2]["id"] + "/move",
            headers=h,
            json={"version": 1, "status": "backlog"},
        ).status_code
        == 409
    )


def test_move_rejects_unavailable_anchors_self_and_invalid_transition(
    client, alice, workspace_id
):
    path, h, rows = setup_board(client, alice, workspace_id)
    route = path + "/" + rows[0]["id"] + "/move"
    assert (
        client.post(
            route,
            headers=h,
            json={"version": 1, "status": "todo", "before_id": rows[0]["id"]},
        ).status_code
        == 422
    )
    assert (
        client.post(
            route,
            headers=h,
            json={"version": 1, "status": "backlog", "before_id": rows[1]["id"]},
        ).status_code
        == 409
    )
    assert (
        client.post(
            route,
            headers=h,
            json={
                "version": 1,
                "status": "todo",
                "before_id": rows[1]["id"],
                "after_id": rows[2]["id"],
            },
        ).status_code
        == 422
    )
    assert (
        client.post(route, headers=h, json={"version": 1, "status": "done"}).status_code
        == 200
    )
    assert (
        client.post(
            route, headers=h, json={"version": 2, "status": "in_progress"}
        ).status_code
        == 409
    )
    assert (
        client.post(route, headers=h, json={"version": 2, "status": "todo"}).status_code
        == 200
    )
    other = client.post("/api/v1/workspaces", headers=h, json={"name": "Other"}).json()[
        "id"
    ]
    assert (
        client.post(
            route.replace(workspace_id, other),
            headers=h,
            json={"version": 3, "status": "backlog"},
        ).status_code
        == 404
    )
    assert (
        client.patch(
            path + "/" + rows[0]["id"], headers=h, json={"version": 3, "archived": True}
        ).status_code
        == 200
    )
    assert (
        client.post(route, headers=h, json={"version": 4, "status": "todo"}).status_code
        == 404
    )


def test_pagination_filters_before_page_boundary(client, alice, workspace_id):
    path, h, rows = setup_board(client, alice, workspace_id)
    first = client.get(path, headers=h, params={"limit": 2}).json()
    second = client.get(path, headers=h, params={"limit": 2, "offset": 2}).json()
    assert [r["id"] for r in first + second] == [r["id"] for r in rows]
    assert (
        client.get(path, headers=h, params={"q": "Task 2", "limit": 1}).json()[0]["id"]
        == rows[2]["id"]
    )
    assert client.get(path, headers=h, params={"offset": 3}).json() == []
    assert client.get(path, headers=h, params={"offset": -1}).status_code == 422
