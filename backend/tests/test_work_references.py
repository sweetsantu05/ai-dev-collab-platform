from app.auth import Membership
from app.work_references import ProjectRepository


def test_link_known_references_and_remove_on_disconnect(
    client, alice, workspace_id, session_factory
):
    headers = alice["headers"]
    root = f"/api/v1/workspaces/{workspace_id}"
    project_response = client.post(
        root + "/projects", headers=headers, json={"name": "Delivery", "key": "DEL"}
    )
    assert project_response.status_code == 201
    project = root + "/projects/" + project_response.json()["id"]
    issue_response = client.post(
        project + "/issues", headers=headers, json={"title": "Review implementation"}
    )
    assert issue_response.status_code == 201
    references = (
        project + "/issues/" + issue_response.json()["id"] + "/repository-references"
    )
    repository = client.post(
        root + "/github",
        headers=headers,
        json={"slug": "example/compass", "mode": "fixture"},
    )
    assert repository.status_code == 201
    repo = repository.json()
    data = {"repository_id": repo["id"], "kind": "pull", "reference": "1"}
    assert (
        client.post(
            references, headers=headers, json={**data, "reference": "2"}
        ).status_code
        == 422
    )
    assert (
        client.post(
            references,
            headers=headers,
            json={**data, "reference": "javascript:alert(1)"},
        ).status_code
        == 422
    )
    linked = client.post(references, headers=headers, json=data)
    assert linked.status_code == 201
    assert not linked.json()["external"]
    assert linked.json()["destination"] == "/repositories?repository=" + repo["id"]
    assert (
        client.post(references, headers=headers, json=data).json()["id"]
        == linked.json()["id"]
    )
    assert [
        row["id"]
        for row in client.get(
            project + "/repository-references", headers=headers
        ).json()
    ] == [repo["id"]]
    commit_link = client.post(
        references,
        headers=headers,
        json={**data, "kind": "commit", "reference": repo["commits"][0]["sha"]},
    )
    assert commit_link.status_code == 201
    assert len(client.get(references, headers=headers).json()) == 2

    viewer = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Read-only fixture",
            "email": "references-viewer@example.org",
            "password": "synthetic reference password",
        },
    ).json()
    viewer_headers = {"Authorization": "Bearer " + viewer["access_token"]}
    assert client.get(references, headers=viewer_headers).status_code == 404
    with session_factory.begin() as db:
        db.add(
            Membership(
                workspace_id=workspace_id, user_id=viewer["user"]["id"], role="viewer"
            )
        )
    assert client.get(references, headers=viewer_headers).status_code == 200
    assert client.post(references, headers=viewer_headers, json=data).status_code == 403
    assert (
        client.delete(
            references + "/" + linked.json()["id"], headers=viewer_headers
        ).status_code
        == 403
    )
    assert (
        client.delete(
            references + "/" + commit_link.json()["id"], headers=headers
        ).status_code
        == 204
    )
    assert (
        client.delete(root + "/github/" + repo["id"], headers=headers).status_code
        == 204
    )
    assert client.get(references, headers=headers).json() == []
    assert client.get(project + "/repository-references", headers=headers).json() == []


def test_project_repository_associations_are_scoped_and_disconnect_cascades(
    client, alice, workspace_id, session_factory
):
    headers = alice["headers"]
    root = f"/api/v1/workspaces/{workspace_id}"

    def project(workspace, key):
        result = client.post(
            workspace + "/projects", headers=headers, json={"name": key, "key": key}
        )
        assert result.status_code == 201
        return result.json()

    def repository(workspace):
        result = client.post(
            workspace + "/github",
            headers=headers,
            json={"slug": "example/compass", "mode": "fixture"},
        )
        assert result.status_code == 201
        return result.json()

    first = project(root, "ONE")
    second = project(root, "TWO")
    other = client.post("/api/v1/workspaces", headers=headers, json={"name": "Other"})
    assert other.status_code == 201
    foreign = repository(f"/api/v1/workspaces/{other.json()['id']}")
    connected = repository(root)
    first_path = root + "/projects/" + first["id"]
    first_list = first_path + "/repositories"
    second_list = root + "/projects/" + second["id"] + "/repositories"
    target = first_list + "/" + connected["id"]

    assert (
        client.put(first_list + "/" + foreign["id"], headers=headers).status_code == 404
    )
    for _ in range(2):
        assert client.put(target, headers=headers).status_code == 204
    assert [row["id"] for row in client.get(first_list, headers=headers).json()] == [
        connected["id"]
    ]
    assert client.get(second_list, headers=headers).json() == []
    assert (
        client.get(first_path + "/repository-references", headers=headers).json() == []
    )

    account = client.post(
        "/api/v1/auth/register",
        json={
            "email": "project-repo-viewer@example.org",
            "password": "Example password for test",
            "name": "Reader",
        },
    )
    assert account.status_code == 201
    reader = account.json()
    reader_headers = {"Authorization": "Bearer " + reader["access_token"]}
    assert client.get(first_list, headers=reader_headers).status_code == 404
    with session_factory.begin() as db:
        db.add(
            Membership(
                workspace_id=workspace_id, user_id=reader["user"]["id"], role="viewer"
            )
        )
    assert client.get(first_list, headers=reader_headers).status_code == 200
    assert client.delete(target, headers=reader_headers).status_code == 403
    assert client.delete(target, headers=headers).status_code == 204
    assert client.get(first_list, headers=headers).json() == []
    assert client.put(target, headers=headers).status_code == 204
    assert (
        client.patch(
            first_path,
            headers=headers,
            json={"status": "archived"},
        ).status_code
        == 200
    )
    assert client.get(first_list, headers=headers).status_code == 200
    assert client.delete(target, headers=headers).status_code == 409
    assert (
        client.delete(root + "/github/" + connected["id"], headers=headers).status_code
        == 204
    )
    assert client.get(first_list, headers=headers).json() == []
    with session_factory() as db:
        assert db.get(ProjectRepository, (first["id"], connected["id"])) is None


def test_cross_workspace_repository_cannot_be_linked(client, alice, workspace_id):
    headers = alice["headers"]
    root = f"/api/v1/workspaces/{workspace_id}"
    other = client.post(
        "/api/v1/workspaces", headers=headers, json={"name": "Other workspace"}
    ).json()
    connected = client.post(
        f"/api/v1/workspaces/{other['id']}/github",
        headers=headers,
        json={"slug": "example/compass", "mode": "fixture"},
    )
    assert connected.status_code == 201
    project = client.post(
        root + "/projects", headers=headers, json={"name": "Delivery", "key": "DEL"}
    ).json()
    path = root + "/projects/" + project["id"] + "/issues"
    issue = client.post(
        path, headers=headers, json={"title": "Do not link across workspaces"}
    ).json()
    assert (
        client.post(
            path + "/" + issue["id"] + "/repository-references",
            headers=headers,
            json={
                "repository_id": connected.json()["id"],
                "kind": "pull",
                "reference": "1",
            },
        ).status_code
        == 404
    )
