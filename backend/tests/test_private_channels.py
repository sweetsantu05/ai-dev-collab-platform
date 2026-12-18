"""Private authorization is tested through every content-bearing read path."""

from uuid import uuid4

import pytest
from starlette.websockets import WebSocketDisconnect

from app import collab_socket
from app.auth import Membership
from app.collab_models import ChannelAccess


def peer(client, db, workspace_id, role="developer"):
    body = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Bob",
            "email": f"{uuid4()}@example.org",
            "password": "a safe synthetic password",
        },
    ).json()
    db.add(Membership(workspace_id=workspace_id, user_id=body["user"]["id"], role=role))
    db.commit()
    return (
        body["user"]["id"],
        {"Authorization": "Bearer " + body["access_token"]},
        body["access_token"],
    )


def test_private_channel_content_and_notices_follow_current_grants(
    client, alice, workspace_id, db
):
    bob, bh, _ = peer(client, db, workspace_id, "admin")
    root = f"/api/v1/workspaces/{workspace_id}"
    channel = client.post(
        root + "/channels",
        headers=alice["headers"],
        json={"name": "Confidential", "private": True},
    ).json()
    path = root + "/channels/" + channel["id"]
    assert (
        client.get(root + "/channels", headers=bh).json() == []
    )  # admin is not implicit private access
    assert client.get(path + "/messages", headers=bh).status_code == 404
    assert client.get(path + "/members", headers=bh).status_code == 404
    assert client.put(path + "/members/" + bob, headers=bh).status_code == 404
    sent = client.post(
        path + "/messages",
        headers=alice["headers"],
        json={
            "body": "secret fixture",
            "client_id": str(uuid4()),
            "mention_ids": [bob],
        },
    ).json()
    assert client.get(root + "/search?q=secret", headers=bh).json()["messages"] == []
    assert client.get(root + "/activity", headers=bh).json() == []
    assert client.get(root + "/notifications", headers=bh).json()["unread"] == 0
    assert (
        client.patch(
            path + "/messages/" + str(sent["id"]), headers=bh, json={"body": "leaked"}
        ).status_code
        == 404
    )
    assert (
        client.put(path + "/members/" + bob, headers=alice["headers"]).status_code
        == 204
    )
    assert (
        client.put(path + "/members/" + bob, headers=alice["headers"]).status_code
        == 204
    )
    assert len(client.get(path + "/members", headers=bh).json()) == 2
    assert (
        client.get(path + "/messages", headers=bh).json()[0]["body"] == "secret fixture"
    )
    assert (
        len(client.get(root + "/search?q=secret", headers=bh).json()["messages"]) == 1
    )
    # A notice retained in SQL must disappear when its channel authorization is revoked.
    client.post(
        path + "/messages",
        headers=alice["headers"],
        json={
            "body": "another secret",
            "client_id": str(uuid4()),
            "mention_ids": [bob],
        },
    )
    assert client.get(root + "/notifications", headers=bh).json()["unread"] == 1
    notice = client.get(root + "/notifications", headers=bh).json()["items"][0]
    assert notice["channel_id"] == channel["id"]
    assert (
        client.delete(
            path + "/members/" + alice["user"]["id"], headers=alice["headers"]
        ).status_code
        == 409
    )
    assert (
        client.delete(path + "/members/" + bob, headers=alice["headers"]).status_code
        == 204
    )
    assert client.get(root + "/notifications", headers=bh).json()["items"] == []
    assert client.get(root + "/activity", headers=bh).json() == []
    assert client.get(root + "/search?q=secret", headers=bh).json()["messages"] == []
    assert (
        client.post(
            path + "/messages",
            headers=bh,
            json={"body": "denied", "client_id": str(uuid4())},
        ).status_code
        == 404
    )


def test_live_private_revocation_and_membership_fk_cleanup(
    client, alice, workspace_id, db, session_factory, monkeypatch
):
    bob, _, token = peer(client, db, workspace_id)
    monkeypatch.setattr(collab_socket, "SessionLocal", session_factory)
    root = f"/api/v1/workspaces/{workspace_id}"
    channel = client.post(
        root + "/channels",
        headers=alice["headers"],
        json={"name": "Private live", "private": True},
    ).json()["id"]
    path = root + "/channels/" + channel
    with client.websocket_connect(path + "/live") as socket:
        socket.send_json({"token": token})
        with pytest.raises(WebSocketDisconnect):
            socket.receive_json()
    client.put(path + "/members/" + bob, headers=alice["headers"])
    with client.websocket_connect(path + "/live") as socket:
        socket.send_json({"token": token})
        assert "Bob" in socket.receive_json()["online"]
        client.delete(path + "/members/" + bob, headers=alice["headers"])
        socket.send_json({"type": "heartbeat"})
        with pytest.raises(WebSocketDisconnect) as closed:
            socket.receive_json()
        assert closed.value.code == 1008
    client.put(path + "/members/" + bob, headers=alice["headers"])
    db.expire_all()
    assert db.get(ChannelAccess, (channel, bob))
    db.delete(db.get(Membership, (workspace_id, bob)))
    db.commit()
    assert db.get(ChannelAccess, (channel, bob)) is None
    # A later workspace rejoin never resurrects an old private grant.
    db.add(Membership(workspace_id=workspace_id, user_id=bob, role="developer"))
    db.commit()
    assert (
        client.get(
            path + "/messages", headers={"Authorization": "Bearer " + token}
        ).status_code
        == 404
    )


def test_private_grants_reject_foreign_members_and_viewer_management(
    client, alice, workspace_id, db
):
    bob, bh, _ = peer(client, db, workspace_id, "viewer")
    root = f"/api/v1/workspaces/{workspace_id}"
    channel = client.post(
        root + "/channels",
        headers=alice["headers"],
        json={"name": "Scoped", "private": True},
    ).json()["id"]
    path = root + "/channels/" + channel
    assert (
        client.put(
            path + "/members/" + str(uuid4()), headers=alice["headers"]
        ).status_code
        == 404
    )
    assert (
        client.put(path + "/members/not-a-uuid", headers=alice["headers"]).status_code
        == 422
    )
    client.put(path + "/members/" + bob, headers=alice["headers"])
    assert client.get(path + "/messages", headers=bh).status_code == 200
    assert client.get(root + "/channels", headers=bh).json()[0]["can_manage"] is False
    assert (
        client.put(path + "/members/" + alice["user"]["id"], headers=bh).status_code
        == 403
    )
    assert (
        client.post(
            path + "/messages",
            headers=bh,
            json={"body": "readonly", "client_id": str(uuid4())},
        ).status_code
        == 403
    )
    other = client.post(
        "/api/v1/workspaces", headers=alice["headers"], json={"name": "Other"}
    ).json()["id"]
    assert (
        client.get(
            path.replace(workspace_id, other) + "/messages", headers=alice["headers"]
        ).status_code
        == 404
    )


def test_private_channel_management_survives_departure_and_downgrade(
    client, alice, workspace_id, db
):
    creator, creator_headers, _ = peer(client, db, workspace_id)
    deputy, deputy_headers, _ = peer(client, db, workspace_id, "qa")
    viewer, viewer_headers, _ = peer(client, db, workspace_id, "viewer")
    root = f"/api/v1/workspaces/{workspace_id}"
    owner_headers = alice["headers"]
    created = client.post(
        root + "/channels",
        headers=creator_headers,
        json={"name": "Private custody", "private": True},
    )
    assert created.status_code == 201
    path = root + "/channels/" + created.json()["id"]
    recovery = path + "/manager/recover"
    for member_id in (deputy, viewer):
        assert (
            client.put(
                path + "/members/" + member_id, headers=creator_headers
            ).status_code
            == 204
        )
    assert (
        client.post(
            path + "/messages",
            headers=creator_headers,
            json={"body": "Existing private history", "client_id": str(uuid4())},
        ).status_code
        == 201
    )
    assert client.post(recovery, headers=deputy_headers).status_code == 409
    assert client.post(recovery, headers=owner_headers).status_code == 404
    assert (
        client.put(path + "/manager/" + viewer, headers=creator_headers).status_code
        == 422
    )
    assert (
        client.put(
            path + "/manager/" + alice["user"]["id"], headers=creator_headers
        ).status_code
        == 404
    )

    assert (
        client.delete(root + "/members/" + creator, headers=owner_headers).status_code
        == 204
    )
    assert (
        client.get(root + "/channels", headers=deputy_headers).json()[0]["can_recover"]
        is True
    )
    assert client.post(recovery, headers=viewer_headers).status_code == 403
    assert client.post(recovery, headers=deputy_headers).status_code == 204
    assert client.get(path + "/messages", headers=owner_headers).status_code == 404
    assert client.get(root + "/admin/audit", headers=owner_headers).status_code == 200
    assert (
        "channel.manager_recovered"
        not in client.get(root + "/activity", headers=owner_headers).text
    )
    assert (
        "channel.manager_recovered"
        in client.get(root + "/activity", headers=deputy_headers).text
    )
    assert (
        client.get(root + "/notifications", headers=viewer_headers).json()["unread"]
        == 0
    )

    assert (
        client.patch(
            root + "/members/" + deputy, headers=owner_headers, json={"role": "viewer"}
        ).status_code
        == 204
    )
    assert (
        client.patch(
            root + "/members/" + viewer,
            headers=owner_headers,
            json={"role": "developer"},
        ).status_code
        == 204
    )
    assert client.post(recovery, headers=viewer_headers).status_code == 204
    assert (
        client.patch(
            root + "/members/" + deputy, headers=owner_headers, json={"role": "qa"}
        ).status_code
        == 204
    )
    assert (
        client.put(path + "/manager/" + deputy, headers=viewer_headers).status_code
        == 204
    )
    assert (
        client.get(root + "/channels", headers=viewer_headers).json()[0]["can_manage"]
        is False
    )
    assert (
        client.get(root + "/channels", headers=deputy_headers).json()[0]["can_manage"]
        is True
    )
    assert (
        "Existing private history"
        in client.get(path + "/messages", headers=viewer_headers).text
    )
    assert (
        client.post(root + "/ownership/" + viewer, headers=owner_headers).status_code
        == 204
    )
    assert client.get(path + "/messages", headers=owner_headers).status_code == 404


def test_read_cursors_are_private_monotonic_and_exclude_own_messages(
    client, alice, workspace_id, db
):
    bob, bh, _ = peer(client, db, workspace_id)
    root = f"/api/v1/workspaces/{workspace_id}"
    cid = client.post(
        root + "/channels",
        headers=alice["headers"],
        json={"name": "Read tracking", "private": True},
    ).json()["id"]
    path = root + "/channels/" + cid
    assert (
        client.post(path + "/read", headers=bh, json={"message_id": 0}).status_code
        == 404
    )
    client.put(path + "/members/" + bob, headers=alice["headers"])
    ids = [
        client.post(
            path + "/messages",
            headers=alice["headers"],
            json={"body": f"Unread {i}", "client_id": str(uuid4())},
        ).json()["id"]
        for i in range(2)
    ]
    own = client.post(
        path + "/messages",
        headers=bh,
        json={"body": "My message", "client_id": str(uuid4())},
    ).json()["id"]
    assert client.get(root + "/channels", headers=bh).json()[0]["unread"] == 2
    assert (
        client.post(path + "/read", headers=bh, json={"message_id": ids[0]}).json()[
            "message_id"
        ]
        == ids[0]
    )
    assert client.get(root + "/channels", headers=bh).json()[0]["unread"] == 1
    # A viewer can acknowledge their own reads without acquiring write rights.
    db.get(Membership, (workspace_id, bob)).role = "viewer"
    db.commit()
    assert (
        client.post(path + "/read", headers=bh, json={"message_id": own}).json()[
            "message_id"
        ]
        == own
    )
    assert (
        client.post(path + "/read", headers=bh, json={"message_id": ids[0]}).json()[
            "message_id"
        ]
        == own
    )
    assert (
        client.post(path + "/read", headers=bh, json={"message_id": 0}).json()[
            "message_id"
        ]
        == own
    )
    assert client.get(root + "/channels", headers=bh).json()[0]["unread"] == 0
    assert (
        client.get(root + "/channels", headers=alice["headers"]).json()[0]["unread"]
        == 1
    )
    assert (
        client.post(path + "/read", headers=bh, json={"message_id": -1}).status_code
        == 422
    )
    other = client.post(
        root + "/channels", headers=alice["headers"], json={"name": "Another"}
    ).json()["id"]
    foreign = client.post(
        root + "/channels/" + other + "/messages",
        headers=alice["headers"],
        json={"body": "Not this channel", "client_id": str(uuid4())},
    ).json()["id"]
    assert (
        client.post(
            path + "/read", headers=bh, json={"message_id": foreign}
        ).status_code
        == 404
    )
    client.delete(path + "/members/" + bob, headers=alice["headers"])
    assert all(
        row["id"] != cid for row in client.get(root + "/channels", headers=bh).json()
    )
    assert (
        client.post(path + "/read", headers=bh, json={"message_id": own}).status_code
        == 404
    )
