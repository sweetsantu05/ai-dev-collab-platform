from sqlalchemy.exc import OperationalError

from app.db import get_db
from app.main import app


def test_validation_does_not_echo_password_or_sensitive_input(client):
    secret = "synthetic-private-password-" * 20
    response = client.post(
        "/api/v1/auth/register",
        json={"name": "Test", "email": "invalid", "password": secret},
    )
    assert response.status_code == 422
    assert secret not in response.text
    assert all("input" not in item for item in response.json()["detail"])
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["X-Content-Type-Options"] == "nosniff"


def test_body_limit_checks_content_length_and_chunked_bytes(client):
    oversized = b"x" * (2 * 1024 * 1024 + 1)
    assert client.post("/api/v1/auth/register", content=oversized).status_code == 413

    def chunks():
        yield b"x" * (1024 * 1024)
        yield b"x" * (1024 * 1024 + 1)

    assert client.post("/api/v1/auth/register", content=chunks()).status_code == 413


def test_database_failure_is_safe_and_liveness_stays_independent(client):
    def unavailable():
        raise OperationalError(
            "synthetic query",
            {"secret": "not-for-response"},
            Exception("private driver detail"),
        )
        yield

    previous = app.dependency_overrides[get_db]
    app.dependency_overrides[get_db] = unavailable
    try:
        response = client.get("/health/ready")
        assert response.status_code == 503
        assert "private driver detail" not in response.text
        assert client.get("/health/live").status_code == 200
    finally:
        app.dependency_overrides[get_db] = previous


def test_metrics_are_restricted_and_log_query_strings_are_redacted(
    client, session_factory, monkeypatch, caplog
):
    import logging

    from app import observability

    monkeypatch.setenv("METRICS_TOKEN", "synthetic-test-metrics-credential")
    monkeypatch.setattr(observability, "SessionLocal", session_factory)
    assert client.get("/metrics").status_code == 403
    caplog.set_level(logging.INFO, logger="uvicorn.error")
    client.get("/api/v1/health/live?token=synthetic-sensitive-query")
    assert "synthetic-sensitive-query" not in caplog.text
    response = client.get(
        "/metrics",
        headers={"Authorization": "Bearer synthetic-test-metrics-credential"},
    )
    assert response.status_code == 200
    assert 'devcollab_review_jobs{status="queued"} 0.0' in response.text
    assert "synthetic-sensitive-query" not in response.text
