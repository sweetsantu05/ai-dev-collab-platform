"""Actual PostgreSQL concurrent request/stream claims. Synthetic demo processing only."""

import json
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import httpx
from app.ai_provider import provider

assert provider().name == "demo", "This smoke never calls a paid provider"
root = "http://localhost:8000/api/v1"
with httpx.Client(base_url=root, timeout=30) as client:
    account = client.post(
        "/auth/register",
        json={
            "name": "Stream fixture",
            "email": f"stream-{uuid4()}@example.org",
            "password": str(uuid4()),
        },
    )
    account.raise_for_status()
    headers = {"Authorization": "Bearer " + account.json()["access_token"]}
    workspace = client.post(
        "/workspaces", headers=headers, json={"name": "Streaming race"}
    )
    workspace.raise_for_status()
    wid = workspace.json()["id"]
    path = f"/workspaces/{wid}/assistant/requests"
    body = {"question": "Explain deployment", "submission_key": str(uuid4())}

    def submit(_):
        result = httpx.post(root + path, headers=headers, json=body, timeout=30)
        result.raise_for_status()
        return result.json()["id"]

    with ThreadPoolExecutor(max_workers=2) as pool:
        ids = list(pool.map(submit, range(2)))
    assert ids[0] == ids[1]
    endpoint = path + "/" + ids[0]

    def stream(_):
        return httpx.post(
            root + endpoint + "/stream",
            headers=headers,
            json={"attempt": 1},
            timeout=30,
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(stream, range(2)))
    assert sorted(r.status_code for r in responses) == [200, 409]
    frames = [
        json.loads(line)
        for r in responses
        if r.status_code == 200
        for line in r.text.splitlines()
    ]
    assert frames[-1]["type"] == "done"
    row = client.get(endpoint, headers=headers).json()
    assert row["status"] == "completed"
    thread = client.get(
        f"/workspaces/{wid}/intel/conversations/" + row["conversation_id"],
        headers=headers,
    ).json()
    assert len(thread["messages"]) == 1
    print(
        "PASS: PostgreSQL concurrent submission/stream claims publish exactly one conversation message"
    )

    # Input-thread FKs and two-phase cleanup close submit-versus-delete races.
    from app.assistant import AssistantRequest
    from app.db import SessionLocal

    followup = {
        "question": "Follow up on deployment",
        "conversation_id": row["conversation_id"],
        "submission_key": str(uuid4()),
    }

    def create_followup():
        return httpx.post(root + path, headers=headers, json=followup, timeout=30)

    def delete_thread():
        return httpx.delete(
            root + f"/workspaces/{wid}/intel/conversations/" + row["conversation_id"],
            headers=headers,
            timeout=30,
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        pending = pool.submit(create_followup)
        deleted = pool.submit(delete_thread)
        created = pending.result()
        removed = deleted.result()
    assert removed.status_code == 204
    assert created.status_code in {201, 404, 409}, created.status_code
    with SessionLocal() as db:
        original = db.get(AssistantRequest, ids[0])
        assert (
            original.payload == {}
            and original.partial == ""
            and original.conversation_id is None
        )
        if created.status_code == 201:
            child = db.get(AssistantRequest, created.json()["id"])
            assert (
                child.payload == {}
                and child.partial == ""
                and child.conversation_id is None
            )
    print(
        "PASS: PostgreSQL conversation deletion clears request content, including concurrent submissions"
    )
