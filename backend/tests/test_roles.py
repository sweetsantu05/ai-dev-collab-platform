import pytest

from app.auth import Membership


@pytest.mark.parametrize("role", ["owner", "admin", "developer", "qa", "viewer"])
def test_role_permission_matrix(client, alice, workspace_id, db, role):
    # A fixture membership is explicit test data; API role escalation is tested below.
    user = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Member",
            "email": "role@example.org",
            "password": "a secure role password",
        },
    ).json()
    if role == "owner":
        headers = alice["headers"]
    else:
        db.add(
            Membership(workspace_id=workspace_id, user_id=user["user"]["id"], role=role)
        )
        db.commit()
        headers = {"Authorization": "Bearer " + user["access_token"]}
    base = f"/api/v1/workspaces/{workspace_id}"
    assert client.get(base + "/members", headers=headers).status_code == 200
    assert client.post(
        base + "/projects", headers=headers, json={"name": "Project", "key": "ROLE"}
    ).status_code == (403 if role == "viewer" else 201)
    assert client.patch(
        base, headers=headers, json={"name": "Renamed"}
    ).status_code == (200 if role in {"owner", "admin"} else 403)
    assert client.post(
        base + "/invitations",
        headers=headers,
        json={"email": "invited@example.org", "role": "developer"},
    ).status_code == (201 if role in {"owner", "admin"} else 403)
    assert client.post(
        base + "/invitations",
        headers=headers,
        json={"email": "admin@example.org", "role": "admin"},
    ).status_code == (201 if role == "owner" else 403)
    assert client.delete(base, headers=headers).status_code == (
        204 if role == "owner" else 403
    )


def test_owner_protection_and_no_role_escalation(client, alice, workspace_id, db):
    other = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Admin",
            "email": "admin@example.org",
            "password": "a secure admin password",
        },
    ).json()
    db.add(
        Membership(workspace_id=workspace_id, user_id=other["user"]["id"], role="admin")
    )
    db.commit()
    headers = {"Authorization": "Bearer " + other["access_token"]}
    base = f"/api/v1/workspaces/{workspace_id}"
    owner = alice["user"]["id"]
    target = other["user"]["id"]
    assert (
        client.patch(
            base + "/members/" + owner, headers=headers, json={"role": "viewer"}
        ).status_code
        == 403
    )
    assert (
        client.delete(base + "/members/" + owner, headers=alice["headers"]).status_code
        == 403
    )
    assert (
        client.patch(
            base + "/members/" + target, headers=headers, json={"role": "owner"}
        ).status_code
        == 422
    )
    assert (
        client.post(base + "/ownership/" + target, headers=headers).status_code == 403
    )
    assert (
        client.post(base + "/ownership/" + target, headers=alice["headers"]).status_code
        == 204
    )
    roles = {
        row["id"]: row["role"]
        for row in client.get(base + "/members", headers=headers).json()
    }
    assert roles[owner] == "admin" and roles[target] == "owner"
    assert client.delete(base, headers=alice["headers"]).status_code == 403
