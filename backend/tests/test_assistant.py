import json
from uuid import uuid4

import pytest

from app import assistant
from app.ai_provider import Demo


@pytest.fixture(autouse=True)
def stream_database(monkeypatch, session_factory):
    monkeypatch.setattr(assistant, "SessionLocal", session_factory)
    monkeypatch.setattr("app.ai_provider.time.sleep", lambda _: None)


def create(client, alice, workspace_id, **extra):
    path = f"/api/v1/workspaces/{workspace_id}/assistant/requests"
    payload = {
        "question": "Explain deployment",
        "submission_key": str(uuid4()),
        **extra,
    }
    row = client.post(path, headers=alice["headers"], json=payload)
    assert row.status_code == 201
    return path, payload, row.json()


def test_duplicate_key_and_stream_claim_publish_once(
    client, alice, workspace_id, monkeypatch
):
    calls = []
    original = Demo.stream_answer

    def tracked(self, *args):
        calls.append(1)
        yield from original(self, *args)

    monkeypatch.setattr(Demo, "stream_answer", tracked)
    path, payload, row = create(client, alice, workspace_id)
    assert (
        client.post(path, headers=alice["headers"], json=payload).json()["id"]
        == row["id"]
    )
    assert (
        client.post(
            path, headers=alice["headers"], json={**payload, "question": "Changed"}
        ).status_code
        == 409
    )
    stream = client.post(
        path + "/" + row["id"] + "/stream",
        headers=alice["headers"],
        json={"attempt": 1},
    )
    frames = [json.loads(line) for line in stream.text.splitlines()]
    assert len([f for f in frames if f["type"] == "delta"]) > 1
    assert frames[-1]["type"] == "done"
    assert (
        client.post(
            path + "/" + row["id"] + "/stream",
            headers=alice["headers"],
            json={"attempt": 1},
        ).status_code
        == 409
    )
    completed = client.get(path + "/" + row["id"], headers=alice["headers"]).json()
    assert completed["status"] == "completed"
    assert completed["partial"] == "".join(
        f["text"] for f in frames if f["type"] == "delta"
    )
    thread = client.get(
        f"/api/v1/workspaces/{workspace_id}/intel/conversations/"
        + completed["conversation_id"],
        headers=alice["headers"],
    ).json()
    assert len(thread["messages"]) == 1
    assert calls == [1]


def test_interruption_retry_fences_old_attempt(
    client, alice, workspace_id, session_factory
):
    path, _, row = create(client, alice, workspace_id)
    with session_factory() as db:
        saved = db.get(assistant.AssistantRequest, row["id"])
        saved.status = "running"
        db.commit()
    generator = assistant.generate(row["id"], 1, alice["access_token"])
    assert json.loads(next(generator))["type"] == "start"
    assert json.loads(next(generator))["type"] == "delta"
    generator.close()
    stopped = client.get(path + "/" + row["id"], headers=alice["headers"]).json()
    assert stopped["status"] == "interrupted" and stopped["partial"]
    retry = client.post(
        path + "/" + row["id"] + "/retry", headers=alice["headers"], json={"attempt": 1}
    ).json()
    assert retry["attempt"] == 2 and retry["partial"] == ""
    assert (
        client.post(
            path + "/" + row["id"] + "/stream",
            headers=alice["headers"],
            json={"attempt": 1},
        ).status_code
        == 409
    )
    assert (
        client.post(
            path + "/" + row["id"] + "/stream",
            headers=alice["headers"],
            json={"attempt": 2},
        ).status_code
        == 200
    )


def test_authorization_cancellation_and_failed_provider(
    client, alice, workspace_id, monkeypatch
):
    path, _, row = create(client, alice, workspace_id)
    other = client.post(
        "/api/v1/workspaces", headers=alice["headers"], json={"name": "Other"}
    ).json()["id"]
    assert (
        client.get(
            path.replace(workspace_id, other) + "/" + row["id"],
            headers=alice["headers"],
        ).status_code
        == 404
    )
    assert client.get(path + "/" + row["id"]).status_code == 401
    assert (
        client.post(
            path + "/" + row["id"] + "/cancel",
            headers=alice["headers"],
            json={"attempt": 1},
        ).json()["status"]
        == "cancelled"
    )
    assert (
        client.post(
            path + "/" + row["id"] + "/stream",
            headers=alice["headers"],
            json={"attempt": 1},
        ).status_code
        == 409
    )

    def broken(*args):
        yield "Partial output"
        raise ValueError("private upstream detail")

    monkeypatch.setattr(Demo, "stream_answer", broken)
    client.post(
        path + "/" + row["id"] + "/retry", headers=alice["headers"], json={"attempt": 1}
    )
    result = client.post(
        path + "/" + row["id"] + "/stream",
        headers=alice["headers"],
        json={"attempt": 2},
    )
    assert "private upstream detail" not in result.text
    saved = client.get(path + "/" + row["id"], headers=alice["headers"]).json()
    assert saved["status"] == "failed" and saved["partial"] == "Partial output"
    assert saved["conversation_id"] is None


def test_real_adapter_consumes_incremental_sse_without_live_calls(monkeypatch):
    from app.ai_provider import OpenAI, ProviderError

    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-provider-key")
    monkeypatch.setenv("OPENAI_MODEL", "fixture-model")

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def raise_for_status(self):
            pass

        def iter_bytes(self):
            yield b'data: {"choices":[{"delta":{"content":"Hel'
            yield b'lo"}}]}\n\ndata: {"choices":[{"delta":{"content":" world"}}]}\n\n'
            yield b"data: [DONE]\n\n"

    monkeypatch.setattr("app.ai_provider.httpx.stream", lambda *a, **k: Response())
    assert list(OpenAI().stream_answer("Question", [], [])) == ["Hello", " world"]
    monkeypatch.setattr(
        Response,
        "iter_bytes",
        lambda self: iter([b'data: {"choices":[{"delta":{"content":"partial"}}]}\n']),
    )
    with pytest.raises(ProviderError, match="before completion"):
        list(OpenAI().stream_answer("Question", [], []))


def test_same_workspace_colleague_cannot_replay_private_request(
    client, alice, workspace_id, session_factory
):
    from app.auth import Membership

    path, payload, row = create(client, alice, workspace_id)
    other = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Colleague",
            "email": "assistant-colleague@example.org",
            "password": "a synthetic colleague password",
        },
    ).json()
    with session_factory() as db:
        db.add(
            Membership(
                workspace_id=workspace_id, user_id=other["user"]["id"], role="developer"
            )
        )
        db.commit()
    headers = {"Authorization": "Bearer " + other["access_token"]}
    assert client.get(path + "/" + row["id"], headers=headers).status_code == 404
    assert (
        client.post(
            path + "/" + row["id"] + "/stream", headers=headers, json={"attempt": 1}
        ).status_code
        == 404
    )
    separate = client.post(path, headers=headers, json=payload)
    assert separate.status_code == 201 and separate.json()["id"] != row["id"]


def test_late_completion_cannot_overwrite_cancelled_attempt(
    client, alice, workspace_id, session_factory
):
    path, _, row = create(client, alice, workspace_id)
    with session_factory() as db:
        stored = db.get(assistant.AssistantRequest, row["id"])
        stored.status = "running"
        db.commit()
    generator = assistant.generate(row["id"], 1, alice["access_token"])
    next(generator)
    next(generator)
    assert (
        client.post(
            path + "/" + row["id"] + "/cancel",
            headers=alice["headers"],
            json={"attempt": 1},
        ).status_code
        == 200
    )
    remaining = [json.loads(frame) for frame in generator]
    assert remaining[-1]["type"] == "stopped"
    saved = client.get(path + "/" + row["id"], headers=alice["headers"]).json()
    assert saved["status"] == "cancelled" and saved["conversation_id"] is None
