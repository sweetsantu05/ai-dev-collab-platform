import json

import pytest
from fastapi import HTTPException

from app.ai_provider import OpenAI, ProviderError
from app.embeddings import embed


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
    assert all(item.line is None for item in result.findings)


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
