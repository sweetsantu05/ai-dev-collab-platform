from uuid import uuid4

import pytest
from starlette.websockets import WebSocketDisconnect

from app import collab_socket


def channel(client, alice, workspace_id):
    path = f"/api/v1/workspaces/{workspace_id}"
    result = client.post(
        path + "/channels", headers=alice["headers"], json={"name": "Engineering"}
    )
    assert result.status_code == 201
    return path + "/channels/" + result.json()["id"]


def test_live_presence_and_persistent_message(
    client, alice, workspace_id, session_factory, monkeypatch
):
    monkeypatch.setattr(collab_socket, "SessionLocal", session_factory)
    path = channel(client, alice, workspace_id)
    with client.websocket_connect(path + "/live") as socket:
        socket.send_json({"token": alice["access_token"]})
        state = socket.receive_json()
        assert state["online"] == ["Alice"]
        sent = client.post(
            path + "/messages",
            headers=alice["headers"],
            json={"body": "Persist before announcing", "client_id": str(uuid4())},
        )
        assert sent.status_code == 201
        socket.send_json({"type": "heartbeat"})
        assert socket.receive_json()["revision"] > state["revision"]
    history = client.get(path + "/messages", headers=alice["headers"]).json()
    assert history[0]["body"] == "Persist before announcing"
    with client.websocket_connect(path + "/live") as socket:
        socket.send_json({"token": alice["access_token"]})
        assert socket.receive_json()["online"] == ["Alice"]


@pytest.mark.parametrize("frame", [[], "invalid", {"token": "tampered"}])
def test_invalid_websocket_frames_close_with_policy_violation(
    client, alice, workspace_id, session_factory, monkeypatch, frame
):
    monkeypatch.setattr(collab_socket, "SessionLocal", session_factory)
    path = channel(client, alice, workspace_id)
    with client.websocket_connect(path + "/live") as socket:
        socket.send_json(frame)
        with pytest.raises(WebSocketDisconnect) as closed:
            socket.receive_json()
        assert closed.value.code == 1008


def test_socket_denies_other_workspace_and_revoked_session(
    client, alice, workspace_id, session_factory, monkeypatch
):
    monkeypatch.setattr(collab_socket, "SessionLocal", session_factory)
    path = channel(client, alice, workspace_id)
    other = client.post(
        "/api/v1/workspaces", headers=alice["headers"], json={"name": "Other"}
    ).json()["id"]
    for route in [path.replace(workspace_id, other), path]:
        if route == path:
            assert (
                client.post(
                    "/api/v1/auth/logout", headers={"X-Requested-With": "DevCollab"}
                ).status_code
                == 204
            )
        with client.websocket_connect(route + "/live") as socket:
            socket.send_json({"token": alice["access_token"]})
            with pytest.raises(WebSocketDisconnect) as closed:
                socket.receive_json()
            assert closed.value.code == 1008
