from app.auth import Membership


def test_manager_audit_does_not_override_private_channel_grants(
    client, alice, workspace_id, session_factory
):
    owner = alice["headers"]
    prefix = f"/api/v1/workspaces/{workspace_id}"
    other = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Other developer",
            "email": "audit-other@example.org",
            "password": "synthetic audit fixture",
        },
    ).json()
    other_headers = {"Authorization": "Bearer " + other["access_token"]}
    with session_factory.begin() as db:
        db.add(
            Membership(
                workspace_id=workspace_id, user_id=other["user"]["id"], role="developer"
            )
        )
    report = prefix + "/admin/audit"
    assert client.get(report, headers=other_headers).status_code == 403
    assert (
        client.get(prefix + "/admin/diagnostics", headers=other_headers).status_code
        == 403
    )
    assert (
        client.patch(
            prefix + "/members/" + other["user"]["id"],
            headers=owner,
            json={"role": "admin"},
        ).status_code
        == 204
    )
    private = client.post(
        prefix + "/channels",
        headers=other_headers,
        json={"name": "Hidden audit channel", "private": True},
    )
    assert private.status_code == 201, private.text
    audit = client.get(report, headers=owner).json()["items"]
    assert any(
        item["kind"] == "membership.role_changed" and item["actor"] == "Alice"
        for item in audit
    )
    assert all("Hidden audit channel" not in item["summary"] for item in audit)
    assert any(
        "Hidden audit channel" in item["summary"]
        for item in client.get(report, headers=other_headers).json()["items"]
    )
    assert all(
        not item["kind"].startswith("membership.")
        for item in client.get(prefix + "/activity", headers=owner).json()
    )
    assert client.get(prefix + "/admin/diagnostics", headers=owner).json() == {
        "indexing": {},
        "reviews": {},
    }
    assert (
        client.patch(
            prefix + "/members/" + other["user"]["id"],
            headers=owner,
            json={"role": "viewer"},
        ).status_code
        == 204
    )
    assert client.get(report, headers=other_headers).status_code == 403
