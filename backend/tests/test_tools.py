from sqlalchemy import func, select

from app.auth import Membership, now
from app.tools import ToolPreview
from app.work_models import Issue


def setup_preview(client, alice, workspace_id):
    root = f"/api/v1/workspaces/{workspace_id}"
    project = client.post(
        root + "/projects",
        headers=alice["headers"],
        json={"name": "Tool project", "key": "TOOL"},
    ).json()
    body = {
        "name": "draft_issue",
        "project_id": project["id"],
        "issue": {"title": "Confirmed work"},
    }
    response = client.post(
        root + "/intel/tools/invoke", headers=alice["headers"], json=body
    )
    assert response.status_code == 200, response.text
    return root, project, response.json()


def test_write_requires_preview_confirmation_and_replay_is_idempotent(
    client, alice, workspace_id, db
):
    root, _project, preview = setup_preview(client, alice, workspace_id)
    assert db.scalar(select(func.count()).select_from(Issue)) == 0
    path = root + "/intel/tools/previews/" + preview["preview_id"] + "/confirm"
    assert (
        client.post(
            path, headers=alice["headers"], json={"confirmed": False}
        ).status_code
        == 422
    )
    first = client.post(path, headers=alice["headers"], json={"confirmed": True})
    assert first.status_code == 200, first.text
    second = client.post(path, headers=alice["headers"], json={"confirmed": True})
    assert second.json()["id"] == first.json()["id"]
    assert db.scalar(select(func.count()).select_from(Issue)) == 1
    unknown = client.post(
        root + "/intel/tools/invoke",
        headers=alice["headers"],
        json={"name": "execute_shell", "command": "echo unsafe"},
    )
    assert unknown.status_code == 422
    registry = client.get(root + "/intel/tools", headers=alice["headers"]).json()
    assert (
        registry["max_calls_per_request"] == 1 and registry["recursive_calls"] is False
    )


def test_preview_expiry_and_private_ownership(client, alice, workspace_id, db):
    root, _project, preview = setup_preview(client, alice, workspace_id)
    path = root + "/intel/tools/previews/" + preview["preview_id"] + "/confirm"
    colleague = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Colleague",
            "email": "tool-colleague@example.org",
            "password": "a separate colleague password",
        },
    ).json()
    db.add(
        Membership(
            workspace_id=workspace_id, user_id=colleague["user"]["id"], role="developer"
        )
    )
    db.commit()
    assert (
        client.post(
            path,
            headers={"Authorization": "Bearer " + colleague["access_token"]},
            json={"confirmed": True},
        ).status_code
        == 404
    )
    row = db.get(ToolPreview, preview["preview_id"])
    row.expires = now() - 1
    db.commit()
    assert (
        client.post(
            path, headers=alice["headers"], json={"confirmed": True}
        ).status_code
        == 410
    )
    assert db.scalar(select(func.count()).select_from(Issue)) == 0


def test_confirmation_revalidates_project_and_membership(
    client, alice, workspace_id, db
):
    root, project, preview = setup_preview(client, alice, workspace_id)
    path = root + "/intel/tools/previews/" + preview["preview_id"] + "/confirm"
    client.patch(
        root + "/projects/" + project["id"],
        headers=alice["headers"],
        json={"status": "archived"},
    )
    assert (
        client.post(
            path, headers=alice["headers"], json={"confirmed": True}
        ).status_code
        == 409
    )
    assert db.scalar(select(func.count()).select_from(Issue)) == 0
    db.delete(db.get(Membership, (workspace_id, alice["user"]["id"])))
    db.commit()
    assert (
        client.post(
            path, headers=alice["headers"], json={"confirmed": True}
        ).status_code
        == 404
    )
