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


def test_live_membership_revocation_is_checked_on_next_heartbeat(
    client, alice, workspace_id, session_factory, monkeypatch
):
    from app.auth import Membership

    monkeypatch.setattr(collab_socket, "SessionLocal", session_factory)
    path = channel(client, alice, workspace_id)
    with client.websocket_connect(path + "/live") as socket:
        socket.send_json({"token": alice["access_token"]})
        socket.receive_json()
        with session_factory.begin() as db:
            db.delete(db.get(Membership, (workspace_id, alice["user"]["id"])))
        socket.send_json({"type": "heartbeat"})
        with pytest.raises(WebSocketDisconnect) as closed:
            socket.receive_json()
        assert closed.value.code == 1008


def test_mentions_preferences_and_duplicate_delivery(client, alice, workspace_id, db):
    from app.auth import Membership

    other = client.post(
        "/api/v1/auth/register",
        json={
            "email": "notices@example.org",
            "name": "Recipient",
            "password": "a secure notice password",
        },
    ).json()
    db.add(
        Membership(
            workspace_id=workspace_id, user_id=other["user"]["id"], role="developer"
        )
    )
    db.commit()
    oh = {"Authorization": "Bearer " + other["access_token"]}
    path = channel(client, alice, workspace_id)
    base = f"/api/v1/workspaces/{workspace_id}"
    body = {
        "body": "Review please",
        "client_id": str(uuid4()),
        "mention_ids": [other["user"]["id"]],
    }
    first = client.post(path + "/messages", headers=alice["headers"], json=body).json()
    repeated = client.post(
        path + "/messages", headers=alice["headers"], json=body
    ).json()
    assert first["id"] == repeated["id"]
    inbox = client.get(base + "/notifications", headers=oh).json()
    assert inbox["unread"] == 1 and len(inbox["items"]) == 1
    assert (
        client.post(
            base + "/notifications/read",
            headers=alice["headers"],
            params={"notice_id": inbox["items"][0]["id"]},
        ).status_code
        == 200
    )
    assert client.get(base + "/notifications", headers=oh).json()["unread"] == 1
    client.post(base + "/notifications/read", headers=oh)
    assert client.get(base + "/notifications", headers=oh).json()["unread"] == 0
    client.put(base + "/notifications/preferences", headers=oh, json={"enabled": False})
    client.post(
        path + "/messages",
        headers=alice["headers"],
        json={**body, "client_id": str(uuid4())},
    )
    assert len(client.get(base + "/notifications", headers=oh).json()["items"]) == 1
    events = client.get(base + "/activity", headers=oh).json()
    assert sum(e["kind"] == "message.created" for e in events) == 2
    assert (
        client.patch(
            path + "/messages/" + str(first["id"]),
            headers=oh,
            json={"body": "Hijacked"},
        ).status_code
        == 403
    )


def test_presence_expiry_and_viewer_cannot_publish_typing(
    client, alice, workspace_id, session_factory, monkeypatch
):
    from types import SimpleNamespace

    from app.auth import Membership
    from app.collab_models import Lease

    monkeypatch.setattr(collab_socket, "SessionLocal", session_factory)
    clock = SimpleNamespace(time=lambda: 1000)
    monkeypatch.setattr(collab_socket, "time", clock)
    path = channel(client, alice, workspace_id)
    channel_id = path.split("/")[-1]
    with session_factory.begin() as db:
        db.get(Membership, (workspace_id, alice["user"]["id"])).role = "viewer"
        db.add(
            Lease(
                id="expired",
                channel_id=channel_id,
                user_id=alice["user"]["id"],
                until=999,
                typing_until=1100,
            )
        )
    state = collab_socket.snapshot(
        workspace_id, channel_id, alice["access_token"], "current", True, True
    )
    assert state["online"] == ["Alice"] and state["typing"] == []
    with session_factory() as db:
        assert db.get(Lease, "expired") is None
        assert db.get(Lease, "current").typing_until == 0
    clock.time = lambda: 1046
    state = collab_socket.snapshot(
        workspace_id, channel_id, alice["access_token"], "current", False, False
    )
    assert state["online"] == []
    collab_socket.release("current")
    with session_factory() as db:
        assert db.get(Lease, "current") is None


@pytest.mark.parametrize(
    "control", [{"type": "typing", "body": "unapproved"}, {"type": "x" * 100}]
)
def test_invalid_live_controls_close_and_release_presence(
    client, alice, workspace_id, session_factory, monkeypatch, control
):
    from sqlalchemy import func, select

    from app.collab_models import Lease

    monkeypatch.setattr(collab_socket, "SessionLocal", session_factory)
    path = channel(client, alice, workspace_id)
    with client.websocket_connect(path + "/live") as socket:
        socket.send_json({"token": alice["access_token"]})
        socket.receive_json()
        socket.send_json(control)
        with pytest.raises(WebSocketDisconnect) as closed:
            socket.receive_json()
        assert closed.value.code == 1008
    with session_factory() as db:
        assert db.scalar(select(func.count()).select_from(Lease)) == 0
