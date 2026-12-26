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


def test_active_request_limit_preserves_replay_and_fences_retry(
    client, alice, workspace_id, monkeypatch
):
    monkeypatch.setattr(assistant.settings(), "assistant_max_active_requests", 2)
    path, first_payload, first = create(client, alice, workspace_id)
    _, _, second = create(client, alice, workspace_id)
    third_payload = {
        "question": "Explain the release",
        "submission_key": str(uuid4()),
    }
    assert client.post(path, headers=alice["headers"], json=third_payload).status_code == 429
    replay = client.post(path, headers=alice["headers"], json=first_payload)
    assert replay.status_code == 201 and replay.json()["id"] == first["id"]
    assert client.post(
        path + "/" + first["id"] + "/cancel",
        headers=alice["headers"],
        json={"attempt": 1},
    ).status_code == 200
    third = client.post(path, headers=alice["headers"], json=third_payload)
    assert third.status_code == 201
    assert client.post(
        path + "/" + first["id"] + "/retry",
        headers=alice["headers"],
        json={"attempt": 1},
    ).status_code == 429
    assert client.post(
        path + "/" + second["id"] + "/cancel",
        headers=alice["headers"],
        json={"attempt": 1},
    ).status_code == 200
    retry = client.post(
        path + "/" + first["id"] + "/retry",
        headers=alice["headers"],
        json={"attempt": 1},
    )
    assert retry.status_code == 200 and retry.json()["attempt"] == 2


def test_project_context_restricts_documents_repositories_and_history(
    client, alice, workspace_id, session_factory, monkeypatch
):
    from app.intel_models import Knowledge
    from app.retrieval import index_snapshot
    from app.work_references import ProjectRepository

    root = f"/api/v1/workspaces/{workspace_id}"
    project_ids = []
    for key in ("ALPHA", "BETA"):
        response = client.post(
            root + "/projects",
            headers=alice["headers"],
            json={"name": key, "key": key},
        )
        assert response.status_code == 201
        project_ids.append(response.json()["id"])
    repo = client.post(
        root + "/github",
        headers=alice["headers"],
        json={"slug": "example/compass", "mode": "fixture"},
    )
    assert repo.status_code == 201
    repo_id = repo.json()["id"]
    with session_factory.begin() as db:
        for project_id, title in zip(project_ids, ("Alpha", "Beta"), strict=True):
            db.add(
                Knowledge(
                    workspace_id=workspace_id,
                    user_id=alice["user"]["id"],
                    project_id=project_id,
                    title=title,
                    body=f"deployment guidance for {title}",
                    tags=[],
                )
            )
        index_snapshot(
            db,
            workspace_id,
            repo_id,
            "main",
            "a" * 40,
            {"deploy.md": "deployment repository guidance"},
        )
    project = project_ids[0]
    path, _, row = create(client, alice, workspace_id, project_id=project)
    response = client.post(
        path + "/" + row["id"] + "/stream",
        headers=alice["headers"],
        json={"attempt": 1},
    )
    frames = [json.loads(line) for line in response.text.splitlines()]
    sources = frames[0]["sources"]
    assert [source["title"] for source in sources] == ["Alpha"]
    assert row["project_id"] == project
    assert frames[-1]["type"] == "done"
    conversation_id = frames[-1]["conversation_id"]
    conversation = client.get(
        root + "/intel/conversations/" + conversation_id,
        headers=alice["headers"],
    ).json()
    assert conversation["messages"][0]["citations"] == [
        {"number": 1, "source_id": sources[0]["id"], "kind": "knowledge"}
    ]

    with session_factory.begin() as db:
        db.add(ProjectRepository(project_id=project, repository_id=repo_id))
    _, _, linked = create(client, alice, workspace_id, project_id=project)
    linked_response = client.post(
        path + "/" + linked["id"] + "/stream",
        headers=alice["headers"],
        json={"attempt": 1},
    )
    linked_sources = json.loads(linked_response.text.splitlines()[0])["sources"]
    assert {source["title"] for source in linked_sources} == {"Alpha", "deploy.md"}

    captured = []
    original = Demo.stream_answer

    def tracked(self, question, sources, history):
        captured.append(history)
        yield from original(self, question, sources, history)

    monkeypatch.setattr(Demo, "stream_answer", tracked)
    _, _, other = create(
        client,
        alice,
        workspace_id,
        project_id=project_ids[1],
        conversation_id=conversation_id,
    )
    other_response = client.post(
        path + "/" + other["id"] + "/stream",
        headers=alice["headers"],
        json={"attempt": 1},
    )
    other_frames = [json.loads(line) for line in other_response.text.splitlines()]
    assert [source["title"] for source in other_frames[0]["sources"]] == ["Beta"]
    assert captured == [[]]


def test_project_scope_rejects_foreign_project_and_unlinked_source_during_stream(
    client, alice, workspace_id, session_factory
):
    from app.retrieval import index_snapshot
    from app.work_references import ProjectRepository

    root = f"/api/v1/workspaces/{workspace_id}"
    project = client.post(
        root + "/projects",
        headers=alice["headers"],
        json={"name": "Alpha", "key": "ALPHA"},
    ).json()["id"]
    other_workspace = client.post(
        "/api/v1/workspaces", headers=alice["headers"], json={"name": "Other"}
    ).json()["id"]
    other_project = client.post(
        f"/api/v1/workspaces/{other_workspace}/projects",
        headers=alice["headers"],
        json={"name": "Other", "key": "OTHER"},
    ).json()["id"]
    path = root + "/assistant/requests"
    forbidden = client.post(
        path,
        headers=alice["headers"],
        json={
            "question": "deployment",
            "submission_key": str(uuid4()),
            "project_id": other_project,
        },
    )
    assert forbidden.status_code == 404
    repo_id = client.post(
        root + "/github",
        headers=alice["headers"],
        json={"slug": "example/compass", "mode": "fixture"},
    ).json()["id"]
    with session_factory.begin() as db:
        db.add(ProjectRepository(project_id=project, repository_id=repo_id))
        index_snapshot(
            db,
            workspace_id,
            repo_id,
            "main",
            "a" * 40,
            {"deploy.md": "deployment procedure"},
        )
    _, _, row = create(client, alice, workspace_id, project_id=project)
    with session_factory.begin() as db:
        db.get(assistant.AssistantRequest, row["id"]).status = "running"
    generator = assistant.generate(row["id"], 1, alice["access_token"])
    first = json.loads(next(generator))
    assert first["type"] == "start" and first["sources"][0]["title"] == "deploy.md"
    with session_factory.begin() as db:
        db.delete(db.get(ProjectRepository, (project, repo_id)))
    assert json.loads(next(generator))["type"] == "error"
    assert (
        client.get(path + "/" + row["id"], headers=alice["headers"]).json()["status"]
        == "failed"
    )


def test_repository_and_selected_document_contexts_are_bounded(
    client, alice, workspace_id, session_factory
):
    from datetime import UTC, datetime

    from app.github_routes import Connection
    from app.intel_models import Knowledge
    from app.retrieval import index_snapshot

    with session_factory.begin() as db:
        first = Connection(
            workspace_id=workspace_id,
            slug="sample/first",
            mode="fixture",
            snapshot={},
            synced_at=datetime.now(UTC),
        )
        second = Connection(
            workspace_id=workspace_id,
            slug="sample/second",
            mode="fixture",
            snapshot={},
            synced_at=datetime.now(UTC),
        )
        chosen = Knowledge(
            workspace_id=workspace_id,
            user_id=alice["user"]["id"],
            title="Selected",
            body="deployment selected guidance",
            tags=[],
        )
        ignored = Knowledge(
            workspace_id=workspace_id,
            user_id=alice["user"]["id"],
            title="Ignored",
            body="deployment ignored guidance",
            tags=[],
        )
        db.add_all([first, second, chosen, ignored])
        db.flush()
        ids = first.id, second.id, chosen.id, ignored.id
        index_snapshot(
            db,
            workspace_id,
            first.id,
            "main",
            "a" * 40,
            {"first.md": "deployment first instructions"},
        )
        index_snapshot(
            db,
            workspace_id,
            second.id,
            "main",
            "b" * 40,
            {"second.md": "deployment second instructions"},
        )
    first_id, second_id, chosen_id, ignored_id = ids
    path, payload, repository = create(
        client,
        alice,
        workspace_id,
        repository_id=first_id,
    )
    stream = client.post(
        path + "/" + repository["id"] + "/stream",
        headers=alice["headers"],
        json={"attempt": 1},
    )
    sources = json.loads(stream.text.splitlines()[0])["sources"]
    assert [source["title"] for source in sources] == ["first.md"]
    assert repository["repository_id"] == first_id
    assert (
        client.post(
            path,
            headers=alice["headers"],
            json={**payload, "repository_id": second_id},
        ).status_code
        == 409
    )

    _, _, selected = create(
        client,
        alice,
        workspace_id,
        document_ids=[chosen_id],
    )
    stream = client.post(
        path + "/" + selected["id"] + "/stream",
        headers=alice["headers"],
        json={"attempt": 1},
    )
    sources = json.loads(stream.text.splitlines()[0])["sources"]
    assert [source["title"] for source in sources] == ["Selected"]
    assert selected["document_ids"] == [chosen_id]
    assert (
        client.post(
            path,
            headers=alice["headers"],
            json={
                "question": "deployment",
                "submission_key": str(uuid4()),
                "document_ids": [chosen_id, ignored_id],
                "retrieval_mode": "vector",
            },
        ).status_code
        == 422
    )
    with session_factory.begin() as db:
        db.get(Knowledge, ignored_id).archived = True
    assert (
        client.post(
            path,
            headers=alice["headers"],
            json={
                "question": "deployment",
                "submission_key": str(uuid4()),
                "document_ids": [ignored_id],
            },
        ).status_code
        == 404
    )


def test_project_context_includes_only_its_issues_and_sprints(
    client, alice, workspace_id, session_factory
):
    from datetime import date

    from app.work_models import Sprint

    root = f"/api/v1/workspaces/{workspace_id}"
    projects = [
        client.post(
            root + "/projects",
            headers=alice["headers"],
            json={"name": key, "key": key},
        ).json()["id"]
        for key in ("ALPHA", "BETA")
    ]
    for project in projects:
        response = client.post(
            root + "/projects/" + project + "/issues",
            headers=alice["headers"],
            json={"title": "deployment task", "description": "deployment release plan"},
        )
        assert response.status_code == 201
    with session_factory.begin() as db:
        for project, name in zip(projects, ("Alpha", "Beta"), strict=True):
            db.add(
                Sprint(
                    project_id=project,
                    name=name + " deployment sprint",
                    goal="deployment goal",
                    start_date=date(2026, 1, 1),
                    end_date=date(2026, 1, 14),
                    status="planned",
                )
            )
    path, _, row = create(client, alice, workspace_id, project_id=projects[0])
    response = client.post(
        path + "/" + row["id"] + "/stream",
        headers=alice["headers"],
        json={"attempt": 1},
    )
    sources = json.loads(response.text.splitlines()[0])["sources"]
    assert {source["kind"] for source in sources} == {"issue", "sprint"}
    assert any(source["title"].startswith("ALPHA-") for source in sources)
    assert any(source["title"].startswith("Alpha") for source in sources)
    assert all(
        "BETA" not in source["title"] and "Beta" not in source["title"]
        for source in sources
    )


def test_unsupported_model_citation_cannot_complete_or_persist(
    client, alice, workspace_id, session_factory, monkeypatch
):
    from app.intel_models import Knowledge

    with session_factory.begin() as db:
        db.add(
            Knowledge(
                workspace_id=workspace_id,
                user_id=alice["user"]["id"],
                title="Deployment note",
                body="deployment procedure",
                tags=[],
            )
        )
    monkeypatch.setattr(
        Demo, "stream_answer", lambda *args: iter(["Invented citation [9]"])
    )
    path, _, row = create(client, alice, workspace_id)
    response = client.post(
        path + "/" + row["id"] + "/stream",
        headers=alice["headers"],
        json={"attempt": 1},
    )
    assert json.loads(response.text.splitlines()[-1])["type"] == "error"
    saved = client.get(path + "/" + row["id"], headers=alice["headers"]).json()
    assert saved["status"] == "failed" and saved["conversation_id"] is None
    monkeypatch.setattr(Demo, "answer", lambda *args: "Invented citation [9]")
    legacy = client.post(
        f"/api/v1/workspaces/{workspace_id}/intel/ask",
        headers=alice["headers"],
        json={"question": "deployment"},
    )
    assert legacy.status_code == 503


def test_workspace_document_archival_stops_inflight_citation(
    client, alice, workspace_id, session_factory
):
    from app.intel_models import Knowledge

    with session_factory.begin() as db:
        document = Knowledge(
            workspace_id=workspace_id,
            user_id=alice["user"]["id"],
            title="Deployment note",
            body="deployment procedure",
            tags=[],
        )
        db.add(document)
        db.flush()
        document_id = document.id
    path, _, row = create(client, alice, workspace_id)
    with session_factory.begin() as db:
        db.get(assistant.AssistantRequest, row["id"]).status = "running"
    generator = assistant.generate(row["id"], 1, alice["access_token"])
    assert json.loads(next(generator))["type"] == "start"
    with session_factory.begin() as db:
        db.get(Knowledge, document_id).archived = True
    assert json.loads(next(generator))["type"] == "error"
    saved = client.get(path + "/" + row["id"], headers=alice["headers"]).json()
    assert saved["status"] == "failed" and saved["conversation_id"] is None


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
    assert client.delete(path + "/" + row["id"], headers=headers).status_code == 404
    assert (
        client.post(
            path + "/" + row["id"] + "/stream", headers=headers, json={"attempt": 1}
        ).status_code
        == 404
    )
    separate = client.post(path, headers=headers, json=payload)
    assert separate.status_code == 201 and separate.json()["id"] != row["id"]
    assert [
        item["id"] for item in client.get(path, headers=alice["headers"]).json()
    ] == [row["id"]]
    assert [item["id"] for item in client.get(path, headers=headers).json()] == [
        separate.json()["id"]
    ]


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


def test_erasing_running_request_fences_generation_and_keeps_key_tombstone(
    client, alice, workspace_id, session_factory
):
    path, payload, row = create(client, alice, workspace_id)
    with session_factory() as db:
        saved = db.get(assistant.AssistantRequest, row["id"])
        saved.status = "running"
        db.commit()
    generator = assistant.generate(row["id"], 1, alice["access_token"])
    next(generator)
    next(generator)
    assert (
        client.delete(path + "/" + row["id"], headers=alice["headers"]).status_code
        == 204
    )
    assert json.loads(next(generator))["type"] == "stopped"
    saved = client.get(path + "/" + row["id"], headers=alice["headers"]).json()
    assert saved["content_removed"] is True and saved["partial"] == ""
    assert (
        client.post(path, headers=alice["headers"], json=payload).json()["id"]
        == row["id"]
    )
    assert (
        client.post(
            path + "/" + row["id"] + "/retry",
            headers=alice["headers"],
            json={"attempt": saved["attempt"]},
        ).status_code
        == 410
    )
    assert (
        client.post(
            path + "/" + row["id"] + "/stream",
            headers=alice["headers"],
            json={"attempt": saved["attempt"]},
        ).status_code
        == 410
    )
    with session_factory() as db:
        assert db.get(assistant.AssistantRequest, row["id"]).payload == {}


def test_conversation_delete_erases_completed_and_pending_request_content(
    client, alice, workspace_id, session_factory
):
    path, payload, row = create(client, alice, workspace_id)
    result = client.post(
        path + "/" + row["id"] + "/stream",
        headers=alice["headers"],
        json={"attempt": 1},
    )
    conversation_id = json.loads(result.text.splitlines()[-1])["conversation_id"]
    _, _, pending = create(client, alice, workspace_id, conversation_id=conversation_id)
    assert (
        client.delete(
            f"/api/v1/workspaces/{workspace_id}/intel/conversations/" + conversation_id,
            headers=alice["headers"],
        ).status_code
        == 204
    )
    with session_factory() as db:
        for identifier in (row["id"], pending["id"]):
            stored = db.get(assistant.AssistantRequest, identifier)
            assert (
                stored.payload == {}
                and stored.partial == ""
                and stored.conversation_id is None
            )
    replay = client.post(path, headers=alice["headers"], json=payload).json()
    assert (
        replay["id"] == row["id"]
        and replay["status"] == "completed"
        and replay["conversation_id"] is None
    )
    assert (
        client.post(
            path + "/" + pending["id"] + "/stream",
            headers=alice["headers"],
            json={"attempt": 2},
        ).status_code
        == 410
    )


def test_demoted_member_can_erase_own_request_but_cannot_generate(
    client, alice, workspace_id, session_factory
):
    from app.auth import Membership

    path, payload, _ = create(client, alice, workspace_id)
    other = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Demoted writer",
            "email": "erasure-viewer@example.org",
            "password": "a private erasure fixture password",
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
    row = client.post(path, headers=headers, json=payload).json()
    assert (
        client.patch(
            f"/api/v1/workspaces/{workspace_id}/members/" + other["user"]["id"],
            headers=alice["headers"],
            json={"role": "viewer"},
        ).status_code
        == 204
    )
    assert (
        client.post(
            path + "/" + row["id"] + "/stream", headers=headers, json={"attempt": 1}
        ).status_code
        == 403
    )
    assert client.delete(path + "/" + row["id"], headers=headers).status_code == 204
    assert (
        client.get(path + "/" + row["id"], headers=headers).json()["content_removed"]
        is True
    )


def test_stale_process_recovery_rejects_old_producer_before_provider_call(
    client, alice, workspace_id, session_factory, monkeypatch
):
    path, _, row = create(client, alice, workspace_id)
    calls = []
    original = Demo.stream_answer

    def tracked(self, *args):
        calls.append(1)
        yield from original(self, *args)

    monkeypatch.setattr(Demo, "stream_answer", tracked)
    with session_factory() as db:
        saved = db.get(assistant.AssistantRequest, row["id"])
        saved.status = "running"
        saved.updated = assistant.now() - 91
        db.commit()
    recovered = client.post(
        path + "/" + row["id"] + "/retry", headers=alice["headers"], json={"attempt": 1}
    )
    assert recovered.status_code == 200 and recovered.json()["attempt"] == 2
    assert list(assistant.generate(row["id"], 1, alice["access_token"])) == [
        assistant.event("stopped")
    ]
    assert calls == []
    result = client.post(
        path + "/" + row["id"] + "/stream",
        headers=alice["headers"],
        json={"attempt": 2},
    )
    assert json.loads(result.text.splitlines()[-1])["type"] == "done" and calls == [1]


@pytest.mark.parametrize("external_kind", ["llm", "embedding", "hybrid_embedding"])
def test_external_recovery_requires_fresh_consent_without_changing_keyed_input(
    client, alice, workspace_id, monkeypatch, external_kind
):
    from app.ai_provider import OpenAI

    monkeypatch.setenv("AI_PROVIDER", "openai" if external_kind == "llm" else "demo")
    monkeypatch.setenv(
        "EMBEDDING_PROVIDER", "openai" if external_kind != "llm" else "disabled"
    )
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-fixture-credential")
    monkeypatch.setenv("OPENAI_MODEL", "fixture-model")
    monkeypatch.setattr(
        OpenAI, "stream_answer", lambda *args: iter(["Mocked transport fixture"])
    )
    monkeypatch.setattr(
        "app.embeddings.vector_search",
        lambda *args, **kwargs: {
            "sources": [],
            "mode": "fixture_vectors",
            "provider": "demo",
        },
    )
    path, payload, row = create(
        client,
        alice,
        workspace_id,
        allow_external=True,
        retrieval_mode=(
            "keyword"
            if external_kind == "llm"
            else "hybrid"
            if external_kind == "hybrid_embedding"
            else "vector"
        ),
    )
    endpoint = path + "/" + row["id"]
    assert (
        client.post(
            endpoint + "/stream", headers=alice["headers"], json={"attempt": 1}
        ).status_code
        == 422
    )
    assert (
        client.post(
            endpoint + "/cancel", headers=alice["headers"], json={"attempt": 1}
        ).status_code
        == 200
    )
    assert (
        client.post(
            endpoint + "/retry", headers=alice["headers"], json={"attempt": 1}
        ).status_code
        == 422
    )
    assert (
        client.post(
            endpoint + "/retry",
            headers=alice["headers"],
            json={"attempt": 1, "allow_external": True},
        ).status_code
        == 200
    )
    assert (
        client.post(
            endpoint + "/stream", headers=alice["headers"], json={"attempt": 2}
        ).status_code
        == 422
    )
    completed = client.post(
        endpoint + "/stream",
        headers=alice["headers"],
        json={"attempt": 2, "allow_external": True},
    )
    assert completed.status_code == 200
    assert json.loads(completed.text.splitlines()[-1])["type"] == "done"
    assert (
        client.post(path, headers=alice["headers"], json=payload).json()["id"]
        == row["id"]
    )


def test_external_consent_cannot_change_original_request_and_history_hides_payload(
    client, alice, workspace_id, monkeypatch
):
    path, _, row = create(client, alice, workspace_id)
    monkeypatch.setenv("AI_PROVIDER", "openai")
    assert (
        client.post(
            path + "/" + row["id"] + "/stream",
            headers=alice["headers"],
            json={"attempt": 1, "allow_external": True},
        ).status_code
        == 422
    )
    listing = client.get(path, headers=alice["headers"]).json()
    assert len(listing) == 1 and listing[0]["id"] == row["id"]
    assert all(
        field not in listing[0]
        for field in ("payload", "partial", "fingerprint", "question")
    )
    assert client.get(path, headers=alice["headers"], params={"offset": 1}).json() == []
    assert (
        client.get(path, headers=alice["headers"], params={"offset": -1}).status_code
        == 422
    )


def test_external_stream_has_a_total_deadline_even_when_bytes_keep_arriving(
    monkeypatch,
):
    from app.ai_provider import OpenAI, ProviderError

    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-fixture-credential")
    monkeypatch.setenv("OPENAI_MODEL", "fixture-model")
    ticks = iter([0, 61])
    from types import SimpleNamespace

    monkeypatch.setattr(
        "app.ai_provider.time",
        SimpleNamespace(monotonic=lambda: next(ticks), sleep=lambda _: None),
    )

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def raise_for_status(self):
            pass

        def iter_bytes(self):
            yield b": heartbeat\n"

    monkeypatch.setattr(
        "app.ai_provider.httpx.stream", lambda *args, **kwargs: Response()
    )
    with pytest.raises(ProviderError, match="time limit"):
        list(OpenAI().stream_answer("Question", [], []))
