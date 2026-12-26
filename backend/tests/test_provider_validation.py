import json

import httpx
import pytest
from fastapi import HTTPException
from prometheus_client import REGISTRY

from app.ai_provider import OpenAI, ProviderError
from app.embeddings import embed


def configured_openai(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-provider-key")
    monkeypatch.setenv("OPENAI_MODEL", "fixture-model")
    monkeypatch.setenv("OPENAI_MAX_OUTPUT_TOKENS", "512")


class CompletionResponse:
    def __init__(self, status=200, content=None, headers=None):
        self.status_code = status
        self.headers = headers or {}
        self.content = content or {
            "choices": [{"message": {"content": "Grounded result"}}]
        }

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError(
                "private upstream response",
                request=httpx.Request(
                    "POST", "https://api.openai.com/v1/chat/completions"
                ),
                response=httpx.Response(self.status_code),
            )

    def iter_bytes(self):
        yield json.dumps(self.content).encode()


def test_completion_uses_approved_limits_and_short_rate_hint(monkeypatch):
    configured_openai(monkeypatch)
    responses = [
        CompletionResponse(429, headers={"Retry-After": "2"}),
        CompletionResponse(),
    ]
    calls = []
    waits = []

    def send(*args, **kwargs):
        calls.append(kwargs)
        return responses.pop(0)

    monkeypatch.setattr("app.ai_provider.httpx.stream", send)
    monkeypatch.setattr("app.ai_provider.time.sleep", waits.append)
    assert (
        OpenAI().complete("Ground the answer", {"question": "fixture"}, False)
        == "Grounded result"
    )
    assert len(calls) == 2 and waits == [2]
    assert calls[0]["json"]["max_tokens"] == 512
    assert calls[0]["json"]["model"] == "fixture-model"
    assert (
        REGISTRY.get_sample_value(
            "devcollab_ai_provider_seconds_count",
            {"provider": "openai", "operation": "completion"},
        )
        or 0
    ) >= 1


def test_completion_rejects_long_rate_hint_without_retry(monkeypatch):
    configured_openai(monkeypatch)
    calls = []

    def send(*args, **kwargs):
        calls.append(1)
        return CompletionResponse(429, headers={"Retry-After": "120"})

    monkeypatch.setattr("app.ai_provider.httpx.stream", send)
    with pytest.raises(ProviderError, match="busy"):
        OpenAI().complete("Ground", {}, False)
    assert calls == [1]


def test_completion_exhausts_retryable_statuses_without_extra_call(monkeypatch):
    configured_openai(monkeypatch)
    calls = []
    waits = []

    def send(*args, **kwargs):
        calls.append(1)
        return CompletionResponse(503)

    monkeypatch.setattr("app.ai_provider.httpx.stream", send)
    monkeypatch.setattr("app.ai_provider.time.sleep", waits.append)
    with pytest.raises(ProviderError, match="busy"):
        OpenAI().complete("Ground", {}, False)
    assert calls == [1, 1, 1] and waits == [0.5, 1.0]


def test_non_retryable_status_is_normalized_without_retry(monkeypatch):
    configured_openai(monkeypatch)
    calls = []

    def send(*args, **kwargs):
        calls.append(1)
        return CompletionResponse(401)

    monkeypatch.setattr("app.ai_provider.httpx.stream", send)
    with pytest.raises(ProviderError, match="unavailable or invalid response") as error:
        OpenAI().complete("Ground", {}, False)
    assert "private upstream" not in str(error.value)
    assert calls == [1]


@pytest.mark.parametrize(
    "content",
    [
        {"choices": []},
        {"choices": [{"message": {"content": ""}}]},
        {"other": "private upstream response"},
    ],
)
def test_completion_rejects_malformed_output_without_retry(monkeypatch, content):
    configured_openai(monkeypatch)
    calls = []

    def send(*args, **kwargs):
        calls.append(1)
        return CompletionResponse(content=content)

    monkeypatch.setattr("app.ai_provider.httpx.stream", send)
    with pytest.raises(ProviderError, match="invalid response") as error:
        OpenAI().complete("Ground", {}, False)
    assert "private upstream" not in str(error.value)
    assert calls == [1]


def test_completion_normalizes_timeout_and_does_not_retry(monkeypatch):
    configured_openai(monkeypatch)

    class TimedOut(CompletionResponse):
        def iter_bytes(self):
            raise httpx.ReadTimeout("private upstream response")
            yield b""  # pragma: no cover

    calls = []

    def send(*args, **kwargs):
        calls.append(1)
        return TimedOut()

    monkeypatch.setattr("app.ai_provider.httpx.stream", send)
    with pytest.raises(ProviderError, match="timed out") as error:
        OpenAI().complete("Ground", {}, False)
    assert "private upstream" not in str(error.value)
    assert calls == [1]


def test_completion_stops_at_response_byte_limit(monkeypatch):
    configured_openai(monkeypatch)

    class Oversized(CompletionResponse):
        def iter_bytes(self):
            yield b"x" * 100_001
            raise AssertionError("Must not read more provider bytes")

    monkeypatch.setattr(
        "app.ai_provider.httpx.stream", lambda *args, **kwargs: Oversized()
    )
    with pytest.raises(ProviderError, match="size limit"):
        OpenAI().complete("Ground", {}, False)


@pytest.mark.parametrize(
    ("model", "limit"),
    [("model with spaces", "512"), ("fixture-model", "0"), ("fixture-model", "99999")],
)
def test_invalid_configuration_stops_before_provider_call(monkeypatch, model, limit):
    configured_openai(monkeypatch)
    monkeypatch.setenv("OPENAI_MODEL", model)
    monkeypatch.setenv("OPENAI_MAX_OUTPUT_TOKENS", limit)
    monkeypatch.setattr(
        "app.ai_provider.httpx.stream",
        lambda *args, **kwargs: pytest.fail("Provider must not be called"),
    )
    with pytest.raises(ProviderError, match="configuration"):
        OpenAI().complete("Ground", {}, False)
    with pytest.raises(ProviderError, match="configuration"):
        list(OpenAI().stream_answer("Question", [], []))


def test_missing_credentials_stop_before_provider_call(monkeypatch):
    configured_openai(monkeypatch)
    monkeypatch.delenv("OPENAI_API_KEY")
    monkeypatch.setattr(
        "app.ai_provider.httpx.stream",
        lambda *args, **kwargs: pytest.fail("Provider must not be called"),
    )
    with pytest.raises(ProviderError, match="credentials"):
        OpenAI().complete("Ground", {}, False)
    with pytest.raises(ProviderError, match="credentials"):
        list(OpenAI().stream_answer("Question", [], []))


def test_stream_normalizes_malformed_frame_and_timeout(monkeypatch):
    configured_openai(monkeypatch)

    class StreamResponse(CompletionResponse):
        frames = (b"data: private upstream response\n",)

        def iter_bytes(self):
            yield from self.frames

    monkeypatch.setattr(
        "app.ai_provider.httpx.stream", lambda *args, **kwargs: StreamResponse()
    )
    with pytest.raises(ProviderError, match="invalid stream") as error:
        list(OpenAI().stream_answer("Question", [], []))
    assert "private upstream" not in str(error.value)

    def timeout(self):
        raise httpx.ReadTimeout("private upstream response")
        yield b""  # pragma: no cover

    monkeypatch.setattr(StreamResponse, "iter_bytes", timeout)
    with pytest.raises(ProviderError, match="timed out") as error:
        list(OpenAI().stream_answer("Question", [], []))
    assert "private upstream" not in str(error.value)


def test_stream_cancellation_closes_provider_response(monkeypatch):
    configured_openai(monkeypatch)
    closed = []

    class StreamResponse(CompletionResponse):
        def __exit__(self, *args):
            closed.append(True)

        def iter_bytes(self):
            yield b'data: {"choices":[{"delta":{"content":"first"}}]}\n'
            yield b'data: {"choices":[{"delta":{"content":"second"}}]}\n'

    monkeypatch.setattr(
        "app.ai_provider.httpx.stream", lambda *args, **kwargs: StreamResponse()
    )
    stream = OpenAI().stream_answer("Question", [], [])
    assert next(stream) == "first"
    stream.close()
    assert closed == [True]


def finding(line=1, evidence="return value"):
    return {
        "title": "Observation",
        "category": "correctness",
        "severity": "medium",
        "description": "Review this behavior.",
        "evidence": evidence,
        "line": line,
        "remediation": "Confirm the contract.",
        "confidence": "low",
    }


def test_review_discards_unsupported_source_location(monkeypatch):
    monkeypatch.setattr(
        OpenAI,
        "complete",
        lambda *args: json.dumps(
            {"findings": [finding(99), finding(1, "invented evidence")]}
        ),
    )
    result = OpenAI().review("python", "return value", "")
    assert len(result.findings) == 1
    assert result.findings[0].evidence == "return value"
    assert all(item.line is None for item in result.findings)


def test_review_deduplicates_observations_with_real_source_evidence(monkeypatch):
    monkeypatch.setattr(
        OpenAI,
        "complete",
        lambda *args: json.dumps({"findings": [finding(), finding()]}),
    )
    result = OpenAI().review("python", "return value", "")
    assert len(result.findings) == 1
    assert result.findings[0].line == 1


def test_tool_planner_uses_bounded_structured_output(monkeypatch):
    calls = []

    def complete(self, system, payload, structured, **options):
        calls.append((structured, options, payload))
        return json.dumps(
            {"name": "search_sources", "arguments": {"query": "deployment"}}
        )

    monkeypatch.setattr(OpenAI, "complete", complete)
    proposal = OpenAI().propose_tool("deployment", None)
    assert proposal.name == "search_sources"
    assert calls == [
        (
            True,
            {"deadline_seconds": 30},
            {"task": "deployment", "selected_project_id": None},
        )
    ]
    monkeypatch.setattr(
        OpenAI, "complete", lambda *args, **kwargs: '{"name":"execute_shell"}'
    )
    with pytest.raises(ProviderError, match="invalid tool"):
        OpenAI().propose_tool("run command", None)


@pytest.mark.parametrize(
    "payload", ["{}", '{"findings":[{"severity":"guaranteed"}]}', "not json"]
)
def test_invalid_model_output_is_normalized(monkeypatch, payload):
    monkeypatch.setattr(OpenAI, "complete", lambda *args: payload)
    with pytest.raises(ProviderError, match="malformed"):
        OpenAI().review("python", "pass", "")


@pytest.mark.parametrize("vector", [[1.0] * 63, [float("nan")] * 64, [True] * 64, None])
def test_embedding_output_dimensions_and_finiteness_are_validated(monkeypatch, vector):
    monkeypatch.setenv("EMBEDDING_PROVIDER", "openai")
    monkeypatch.setenv("EMBEDDING_API_KEY", "synthetic-provider-test-credential")

    class Response:
        def raise_for_status(self):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def iter_bytes(self):
            yield json.dumps({"data": [{"index": 0, "embedding": vector}]}).encode()

    monkeypatch.setattr(
        "app.embeddings.httpx.stream", lambda *args, **kwargs: Response()
    )
    with pytest.raises(HTTPException) as result:
        embed(["source snippet"], allow_external=True)
    assert result.value.status_code == 503
    assert "source snippet" not in str(result.value.detail)


def test_embedding_response_size_is_bounded_before_json(monkeypatch):
    monkeypatch.setenv("EMBEDDING_PROVIDER", "openai")
    monkeypatch.setenv("EMBEDDING_API_KEY", "synthetic-provider-test-credential")

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def raise_for_status(self):
            pass

        def iter_bytes(self):
            yield b"x" * 1_000_001
            raise AssertionError("Must stop reading after the byte limit")

    monkeypatch.setattr(
        "app.embeddings.httpx.stream", lambda *args, **kwargs: Response()
    )
    with pytest.raises(HTTPException) as result:
        embed(["source snippet"], allow_external=True)
    assert result.value.status_code == 503
