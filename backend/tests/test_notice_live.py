"""Workspace notice sockets expose only scoped revision/count signals."""

from uuid import uuid4

import pytest
from starlette.websockets import WebSocketDisconnect

from app import collab_socket
from app.auth import Membership
from app.collab import record_activity
from app.collab_models import Channel, ChannelAccess


def path(workspace_id):
    return f"/api/v1/workspaces/{workspace_id}/notifications/live"


def test_notice_socket_resyncs_created_and_read_state(
    client, alice, workspace_id, session_factory, monkeypatch
):
    monkeypatch.setattr(collab_socket, "SessionLocal", session_factory)
    with client.websocket_connect(path(workspace_id)) as socket:
        socket.send_json({"token": alice["access_token"]})
        initial = socket.receive_json()
        assert initial == {"type": "notices", "revision": 0, "total": 0, "unread": 0}

        event_key = "issue:synthetic:assigned:" + str(uuid4())
        with session_factory.begin() as db:
            record_activity(db, workspace_id, None, "issue.assigned", "Assigned work",
                            [alice["user"]["id"]], event_key)
        socket.send_json({"type": "heartbeat"})
        created = socket.receive_json()
        assert created["revision"] > 0 and created["total"] == created["unread"] == 1

        read = client.post(f"/api/v1/workspaces/{workspace_id}/notifications/read",
                           headers=alice["headers"])
        assert read.status_code == 200
        socket.send_json({"type": "heartbeat"})
        assert socket.receive_json() == {**created, "unread": 0}

        other = client.post("/api/v1/workspaces", headers=alice["headers"],
                            json={"name": "Unrelated workspace"}).json()["id"]
        with session_factory.begin() as db:
            record_activity(db, other, None, "issue.assigned", "Other tenant work",
                            [alice["user"]["id"]], "other:tenant:notice")
        socket.send_json({"type": "heartbeat"})
        assert socket.receive_json() == {**created, "unread": 0}

        # Replayed domain writes must not advance the user's notice revision.
        with session_factory.begin() as db:
            record_activity(db, workspace_id, None, "issue.assigned", "Assigned work",
                            [alice["user"]["id"]], event_key)
        socket.send_json({"type": "heartbeat"})
        assert socket.receive_json() == {**created, "unread": 0}


def test_notice_socket_rechecks_membership_and_session(
    client, alice, workspace_id, session_factory, monkeypatch
):
    monkeypatch.setattr(collab_socket, "SessionLocal", session_factory)
    other = client.post("/api/v1/workspaces", headers=alice["headers"],
                        json={"name": "Other workspace"}).json()["id"]
    with client.websocket_connect(path(other)) as socket:
        socket.send_json({"token": alice["access_token"]})
        assert socket.receive_json()["unread"] == 0
    outsider = client.post("/api/v1/auth/register", json={
        "email": "notice-outsider@example.org", "name": "Outsider",
        "password": "a secure notice password",
    }).json()
    with client.websocket_connect(path(other)) as socket:
        socket.send_json({"token": outsider["access_token"]})
        with pytest.raises(WebSocketDisconnect) as closed:
            socket.receive_json()
        assert closed.value.code == 1008
    with client.websocket_connect(path(workspace_id)) as socket:
        socket.send_json({"token": alice["access_token"]})
        socket.receive_json()
        with session_factory.begin() as db:
            db.delete(db.get(Membership, (workspace_id, alice["user"]["id"])))
        socket.send_json({"type": "heartbeat"})
        with pytest.raises(WebSocketDisconnect) as closed:
            socket.receive_json()
        assert closed.value.code == 1008
    with client.websocket_connect(path(other)) as socket:
        socket.send_json({"token": "invalid"})
        with pytest.raises(WebSocketDisconnect) as closed:
            socket.receive_json()
        assert closed.value.code == 1008


def test_notice_socket_signals_private_grant_revocation(
    client, alice, workspace_id, session_factory, monkeypatch
):
    monkeypatch.setattr(collab_socket, "SessionLocal", session_factory)
    with session_factory.begin() as db:
        channel = Channel(workspace_id=workspace_id, name="Private fixture", private=True)
        db.add(channel)
        db.flush()
        db.add(ChannelAccess(channel_id=channel.id, workspace_id=workspace_id,
                             user_id=alice["user"]["id"], manager=False))
        db.flush()
        record_activity(db, workspace_id, None, "message.created", "Private notice",
                        [alice["user"]["id"]], "private:notice", channel.id)
        channel_id = channel.id
    with client.websocket_connect(path(workspace_id)) as socket:
        socket.send_json({"token": alice["access_token"]})
        before = socket.receive_json()
        assert before["total"] == before["unread"] == 1
        with session_factory.begin() as db:
            db.delete(db.get(ChannelAccess, (channel_id, alice["user"]["id"])))
        socket.send_json({"type": "heartbeat"})
        assert socket.receive_json() == {"type": "notices", "revision": 0,
                                         "total": 0, "unread": 0}


def test_notice_socket_rejects_control_frames(client, alice, workspace_id,
                                              session_factory, monkeypatch):
    monkeypatch.setattr(collab_socket, "SessionLocal", session_factory)
    with client.websocket_connect(path(workspace_id)) as socket:
        socket.send_json({"token": alice["access_token"]})
        socket.receive_json()
        socket.send_json({"type": "typing"})
        with pytest.raises(WebSocketDisconnect) as closed:
            socket.receive_json()
        assert closed.value.code == 1008
