"""Real PostgreSQL identity races using only newly created synthetic fixtures."""

from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import httpx
from app.auth import COOKIE, LoginSession, Membership
from app.db import SessionLocal
from sqlalchemy import select

ROOT = "http://localhost:8000/api/v1"
with httpx.Client(base_url=ROOT, timeout=30) as client:

    def account():
        result = client.post(
            "/auth/register",
            json={
                "name": "Identity race fixture",
                "email": f"identity-race-{uuid4()}@example.org",
                "password": str(uuid4()),
            },
        )
        result.raise_for_status()
        return result.json(), result.cookies.get(COOKIE)

    owner, _ = account()
    first, _ = account()
    second, _ = account()
    headers = {"Authorization": "Bearer " + owner["access_token"]}
    workspace = client.post(
        "/workspaces", headers=headers, json={"name": "Ownership race fixture"}
    )
    workspace.raise_for_status()
    wid = workspace.json()["id"]
    with SessionLocal() as db:
        assert db.get_bind().dialect.name == "postgresql"
        db.add_all(
            Membership(workspace_id=wid, user_id=target["user"]["id"], role="developer")
            for target in (first, second)
        )
        db.commit()

    def transfer(target):
        return httpx.post(
            ROOT + f"/workspaces/{wid}/ownership/" + target["user"]["id"],
            headers=headers,
            timeout=30,
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = sorted(pool.map(transfer, (first, second)))
    assert statuses == [204, 403], statuses
    with SessionLocal() as db:
        owners = list(
            db.scalars(
                select(Membership.user_id).where(
                    Membership.workspace_id == wid, Membership.role == "owner"
                )
            )
        )
        assert len(owners) == 1 and owners[0] != owner["user"]["id"]
    print("PASS: concurrent ownership transfer preserves exactly one owner")
    login, cookie = account()

    # Intentionally replay the same refresh credential from two independent clients.
    # Browser api.ts coordinates refresh, so normal UI traffic does not do this.
    def refresh(_):
        return httpx.post(
            ROOT + "/auth/refresh",
            headers={"Cookie": COOKIE + "=" + cookie, "X-Requested-With": "DevCollab"},
            timeout=30,
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = sorted(pool.map(refresh, range(2)))
    assert statuses == [200, 401], statuses
    assert (
        client.get(
            "/auth/me", headers={"Authorization": "Bearer " + login["access_token"]}
        ).status_code
        == 401
    )
    with SessionLocal() as db:
        sessions = list(
            db.scalars(
                select(LoginSession).where(LoginSession.user_id == login["user"]["id"])
            )
        )
        assert len(sessions) == 1 and sessions[0].revoked
    print(
        "PASS: concurrent refresh replay is single-use and revokes the affected session"
    )
