from app.auth import Membership


def test_global_search_returns_scoped_navigation_and_private_threads(
    client, alice, workspace_id, db
):
    h = alice["headers"]
    base = f"/api/v1/workspaces/{workspace_id}"
    project = client.post(
        base + "/projects", headers=h, json={"name": "Orchid project", "key": "ORCHID"}
    ).json()
    issue = client.post(
        base + "/projects/" + project["id"] + "/issues",
        headers=h,
        json={"title": "Orchid issue"},
    ).json()
    document = client.post(
        base + "/intel/knowledge",
        headers=h,
        json={"title": "Orchid knowledge", "body": "Orchid practices"},
    ).json()
    thread = client.post(
        base + "/intel/ask", headers=h, json={"question": "Orchid private conversation"}
    ).json()
    matches = client.get(base + "/search", headers=h, params={"q": "Orchid"}).json()
    assert matches["projects"][0]["href"] == "/projects/" + project["id"]
    assert (
        matches["issues"][0]["href"] == f"/projects/{project['id']}?issue={issue['id']}"
    )
    assert matches["knowledge"][0]["href"].endswith(document["id"])
    assert matches["conversations"][0]["id"] == thread["id"]
    other = client.post(
        "/api/v1/workspaces", headers=h, json={"name": "Another workspace"}
    ).json()["id"]
    assert all(
        not items
        for items in client.get(
            f"/api/v1/workspaces/{other}/search", headers=h, params={"q": "Orchid"}
        )
        .json()
        .values()
    )
    colleague = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Colleague",
            "email": "search-colleague@example.org",
            "password": "a separate search password",
        },
    ).json()
    db.add(
        Membership(
            workspace_id=workspace_id, user_id=colleague["user"]["id"], role="viewer"
        )
    )
    db.commit()
    oh = {"Authorization": "Bearer " + colleague["access_token"]}
    assert (
        client.get(base + "/search", headers=oh, params={"q": "Orchid"}).json()[
            "conversations"
        ]
        == []
    )
    assert (
        client.get(base + "/search", headers=h, params={"q": "%_"}).json()["issues"]
        == []
    )
