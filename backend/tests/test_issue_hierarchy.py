def test_hierarchy_scope_and_versioned_parent_guards(client, alice, workspace_id):
    headers = alice["headers"]
    root = f"/api/v1/workspaces/{workspace_id}/projects"

    def project(key):
        response = client.post(root, headers=headers, json={"name": key, "key": key})
        assert response.status_code == 201
        return root + "/" + response.json()["id"]

    def issue(path, title, parent=None):
        response = client.post(
            path + "/issues",
            headers=headers,
            json={"title": title, "parent_id": parent},
        )
        assert response.status_code == 201
        return response.json()

    path = project("REL")
    branch = issue(path, "Parent")
    child = issue(path, "Child", branch["id"])
    foreign = issue(project("OTH"), "Different project")
    parent_path = path + "/issues/" + branch["id"]
    child_path = path + "/issues/" + child["id"]
    parent_view = client.get(parent_path + "/hierarchy", headers=headers).json()
    assert [row["id"] for row in parent_view["children"]] == [child["id"]]
    assert (
        client.get(child_path + "/hierarchy", headers=headers).json()["parent"]["id"]
        == branch["id"]
    )
    assert (
        client.patch(
            parent_path,
            headers=headers,
            json={"version": branch["version"], "parent_id": child["id"]},
        ).status_code
        == 422
    )
    assert (
        client.patch(
            child_path,
            headers=headers,
            json={"version": child["version"], "parent_id": foreign["id"]},
        ).status_code
        == 404
    )
    assert (
        client.patch(
            child_path, headers=headers, json={"version": 420, "parent_id": None}
        ).status_code
        == 409
    )
    assert (
        client.patch(
            parent_path,
            headers=headers,
            json={"version": branch["version"], "archived": True},
        ).status_code
        == 200
    )
    assert client.get(child_path + "/hierarchy", headers=headers).json()[
        "parent_unavailable"
    ]
    assert (
        client.patch(
            child_path,
            headers=headers,
            json={"version": child["version"], "parent_id": None},
        ).status_code
        == 200
    )
    assert not client.get(child_path + "/hierarchy", headers=headers).json()[
        "parent_unavailable"
    ]


def test_project_knowledge_filter_never_accepts_a_foreign_project(
    client, alice, workspace_id
):
    headers = alice["headers"]
    root = f"/api/v1/workspaces/{workspace_id}"
    project = client.post(
        root + "/projects", headers=headers, json={"name": "Delivery", "key": "DEL"}
    ).json()
    knowledge = root + "/intel/knowledge"
    for title, linked in [("Scoped", project["id"]), ("Workspace only", None)]:
        assert (
            client.post(
                knowledge,
                headers=headers,
                json={"title": title, "body": "Fixture", "project_id": linked},
            ).status_code
            == 201
        )
    assert [
        row["title"]
        for row in client.get(
            knowledge, headers=headers, params={"project_id": project["id"]}
        ).json()
    ] == ["Scoped"]
    other = client.post(
        "/api/v1/workspaces", headers=headers, json={"name": "Other"}
    ).json()
    foreign_scope = f"/api/v1/workspaces/{other['id']}/intel/knowledge"
    assert (
        client.get(
            foreign_scope, headers=headers, params={"project_id": project["id"]}
        ).status_code
        == 404
    )
