"""Exercise persistence and permission boundaries without live network calls."""

import pytest
from pydantic import ValidationError

from app.github_routes import Connect


@pytest.mark.parametrize(
    "slug",
    ["../outside", "team/..", "https://example.org/x", "team/repo?url=other", "a/b/c"],
)
def test_requires_simple_repository_identifier(slug):
    with pytest.raises(ValidationError):
        Connect(mode="public", slug=slug)


def test_connect_inspect_resync_disconnect(client, workspace_id, alice):
    base = f"/api/v1/workspaces/{workspace_id}/github"
    headers = alice["headers"]
    body = {"slug": "example/compass", "mode": "fixture"}
    assert client.get(base).status_code == 401
    connected = client.post(base, json=body, headers=headers)
    assert connected.status_code == 201, connected.text
    cid = connected.json()["id"]
    assert client.post(base, json=body, headers=headers).status_code == 409
    assert client.get(base, headers=headers).json()[0]["slug"] == body["slug"]
    detail = client.get(f"{base}/{cid}/pulls/1", headers=headers).json()
    assert detail["files"][0]["path"] == "routes.py"
    assert (
        client.post(f"{base}/{cid}/sync", headers=headers).json()["commits"]
        == connected.json()["commits"]
    )
    other = client.post(
        "/api/v1/workspaces", headers=headers, json={"name": "Other team"}
    ).json()["id"]
    assert (
        client.delete(
            f"/api/v1/workspaces/{other}/github/{cid}", headers=headers
        ).status_code
        == 404
    )
    assert client.delete(f"{base}/{cid}", headers=headers).status_code == 204
    assert client.get(base, headers=headers).json() == []
