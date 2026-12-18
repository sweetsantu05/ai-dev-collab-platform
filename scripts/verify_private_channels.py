"""Real PostgreSQL grant races and revocation/write ordering; synthetic fixtures only."""

import os
import time
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import httpx
from app.auth import Membership
from app.collab_models import Channel, ChannelAccess, Message
from app.db import SessionLocal
from sqlalchemy import func, select, text

root = os.getenv("DEVCOLLAB_TEST_BASE_URL", "http://localhost:8000/api/v1")
with httpx.Client(base_url=root, timeout=30) as client:

    def account():
        response = client.post(
            "/auth/register",
            json={
                "name": "Private fixture",
                "email": f"private-{uuid4()}@example.org",
                "password": str(uuid4()),
            },
        )
        response.raise_for_status()
        body = response.json()
        return body["user"]["id"], {"Authorization": "Bearer " + body["access_token"]}

    owner, headers = account()
    member, other_headers = account()
    response = client.post(
        "/workspaces", headers=headers, json={"name": "Private concurrency fixture"}
    )
    response.raise_for_status()
    wid = response.json()["id"]
    path = f"/workspaces/{wid}/channels"
    with SessionLocal.begin() as db:
        assert db.get_bind().dialect.name == "postgresql"
        db.add(Membership(workspace_id=wid, user_id=member, role="developer"))
    response = client.post(
        path, headers=headers, json={"name": "Restricted", "private": True}
    )
    response.raise_for_status()
    cid = response.json()["id"]
    path += "/" + cid

    def grant(_):
        return httpx.put(
            root + path + "/members/" + member, headers=headers, timeout=30
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(grant, range(2))) == [204, 204]
    with SessionLocal() as db:
        assert (
            db.scalar(
                select(func.count())
                .select_from(ChannelAccess)
                .where(ChannelAccess.channel_id == cid, ChannelAccess.user_id == member)
            )
            == 1
        )
    print("PASS: concurrent private grants retain one scoped membership")

    with ThreadPoolExecutor(max_workers=1) as pool:
        with SessionLocal.begin() as db:
            # Revoke holds the same parent-row lock used by message writes. Wait
            # for PostgreSQL to report the real blocked writer before committing.
            db.scalar(select(Channel).where(Channel.id == cid).with_for_update())
            pid = db.scalar(text("select pg_backend_pid()"))
            db.delete(db.get(ChannelAccess, (cid, member)))
            db.flush()
            pending = pool.submit(
                httpx.post,
                root + path + "/messages",
                headers=other_headers,
                json={"body": "must not persist", "client_id": str(uuid4())},
                timeout=30,
            )
            deadline = time.monotonic() + 10
            while not db.scalar(
                text(
                    "select count(*) from pg_stat_activity where :pid = ANY(pg_blocking_pids(pid))"
                ),
                {"pid": pid},
            ):
                assert time.monotonic() < deadline, "Writer did not reach channel lock"
                time.sleep(0.05)
        assert pending.result().status_code == 404
    with SessionLocal() as db:
        assert (
            db.scalar(
                select(func.count())
                .select_from(Message)
                .where(Message.channel_id == cid)
            )
            == 0
        )
    assert client.get(path + "/messages", headers=other_headers).status_code == 404
    assert client.get(f"/workspaces/{wid}/activity", headers=other_headers).json() == []
    print("PASS: revoked grant rejects a genuinely blocked concurrent message write")

    # The same fixture now verifies simultaneous first acknowledgements with
    # different watermarks. No extra accounts or throttle exceptions are needed.
    assert grant(0) == 204
    message_ids = []
    for i in range(2):
        sent = client.post(
            path + "/messages",
            headers=headers,
            json={"body": f"Read fixture {i}", "client_id": str(uuid4())},
        )
        sent.raise_for_status()
        message_ids.append(sent.json()["id"])

    def acknowledge(message_id):
        response = httpx.post(
            root + path + "/read",
            headers=other_headers,
            json={"message_id": message_id},
            timeout=30,
        )
        response.raise_for_status()
        return response.json()["message_id"]

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(acknowledge, reversed(message_ids)))
    assert acknowledge(message_ids[0]) == message_ids[1]
    channels = client.get(f"/workspaces/{wid}/channels", headers=other_headers).json()
    assert channels[0]["unread"] == 0
    print(
        "PASS: concurrent and delayed read acknowledgements never move the cursor backward"
    )

    from app.auth import Workspace

    with ThreadPoolExecutor(max_workers=1) as pool:
        with SessionLocal.begin() as db:
            db.scalar(select(Workspace).where(Workspace.id == wid).with_for_update())
            pid = db.scalar(text("select pg_backend_pid()"))
            pending = pool.submit(
                httpx.post,
                root + path + "/messages",
                headers=other_headers,
                json={
                    "body": "removed member must not persist",
                    "client_id": str(uuid4()),
                },
                timeout=30,
            )
            deadline = time.monotonic() + 10
            while not db.scalar(
                text(
                    "select count(*) from pg_stat_activity where :pid = ANY(pg_blocking_pids(pid))"
                ),
                {"pid": pid},
            ):
                assert time.monotonic() < deadline, (
                    "Writer did not reach permission lock"
                )
                time.sleep(0.05)
            db.delete(db.get(Membership, (wid, member)))
        assert pending.result().status_code == 403
    with SessionLocal() as db:
        assert (
            db.scalar(
                select(func.count())
                .select_from(Message)
                .where(Message.channel_id == cid)
            )
            == 2
        )
    print(
        "PASS: workspace removal rejects a blocked writer after permission revalidation"
    )

    with SessionLocal.begin() as db:
        db.add(Membership(workspace_id=wid, user_id=member, role="developer"))
    assert grant(0) == 204
    with SessionLocal.begin() as db:
        db.delete(db.get(Membership, (wid, owner)))

    def recover(_):
        return httpx.post(
            root + path + "/manager/recover", headers=other_headers, timeout=30
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(recover, range(2))) == [204, 409]
    with SessionLocal() as db:
        assert db.get(ChannelAccess, (cid, member)).manager
        assert db.get(ChannelAccess, (cid, owner)) is None
    assert client.get(path + "/messages", headers=headers).status_code == 404
    print("PASS: concurrent recovery assigns one existing grant after the manager leaves")
