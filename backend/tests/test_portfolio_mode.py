"""Public portfolio mode keeps the synthetic guest read-only and mail disabled."""

from types import SimpleNamespace

import pytest
from pydantic import ValidationError

import start_portfolio
from app import portfolio_security
from app.auth import User
from app.db import Settings, settings


def portfolio_config(**changes):
    fields = {
        "app_env": "portfolio",
        "database_url": "postgresql+psycopg://demo:private@db.example.org/demo?sslmode=require",
        "jwt_secret": "a-long-private-signing-secret-with-40-characters",
        "frontend_origin": "https://demo.pages.dev",
        "portfolio_guest_email": "demo-portfolio-guest@example.org",
    }
    return Settings(**(fields | changes))


def test_portfolio_configuration_requires_https_postgres_ssl_and_no_mail():
    assert portfolio_config().app_env == "portfolio"
    for invalid in (
        {"database_url": "sqlite:///local.db"},
        {"database_url": "postgresql+psycopg://demo:private@db.example.org/demo"},
        {"frontend_origin": "http://demo.pages.dev"},
        {"frontend_origin": "https://demo.pages.dev.evil/path"},
        {"portfolio_guest_email": "personal@example.com"},
        {"mail_capture_dir": "/tmp/capture"},
        {"smtp_host": "smtp.example.org", "smtp_from": "mail@example.org"},
    ):
        with pytest.raises(ValidationError):
            portfolio_config(**invalid)


def test_public_guest_can_read_but_cannot_mutate(
    client, alice, workspace_id, session_factory, monkeypatch,
):
    monkeypatch.setattr(settings(), "app_env", "portfolio")
    monkeypatch.setattr(settings(), "portfolio_guest_email", "alice@example.org")
    monkeypatch.setattr(settings(), "frontend_origin", "https://demo.pages.dev")
    monkeypatch.setattr(portfolio_security, "SessionLocal", session_factory)
    with session_factory.begin() as db:
        db.get(User, alice["user"]["id"]).verified = True
    assert client.post("/api/v1/auth/portfolio-demo").status_code == 403
    demo = client.post("/api/v1/auth/portfolio-demo", headers={
        "Origin": "https://demo.pages.dev", "X-Requested-With": "DevCollab",
    })
    assert demo.status_code == 200
    assert demo.json()["user"]["email"] == "alice@example.org"
    assert "secure" in demo.headers["set-cookie"].lower()
    headers = {"Authorization": "bEaReR " + demo.json()["access_token"]}
    assert client.get("/api/v1/workspaces", headers=headers).status_code == 200
    denied = client.post("/api/v1/workspaces", json={"name": "Unauthorized"}, headers=headers)
    assert denied.status_code == 403
    assert "read-only" in denied.json()["detail"]
    assert client.patch("/api/v1/auth/me", json={"name": "Changed"}, headers=headers).status_code == 403
    assert client.post("/api/v1/auth/register", json={
        "email": "visitor@example.org", "name": "Visitor", "password": "a secure password",
    }).status_code == 403
    assert client.post("/api/v1/auth/login", json={
        "email": "alice@example.org", "password": "a strong example password",
    }).status_code == 403
    assert client.post("/api/v1/auth/password/forgot", json={
        "email": "alice@example.org",
    }).status_code == 202
    assert client.get("/api/v1/workspaces", headers=alice["headers"]).json()[0]["id"] == workspace_id
    assert client.post("/api/v1/auth/logout", headers={
        **headers, "Origin": "https://demo.pages.dev", "X-Requested-With": "DevCollab",
    }).status_code == 204


def test_public_demo_endpoint_absent_in_normal_mode(client):
    assert client.post("/api/v1/auth/portfolio-demo").status_code == 404


def test_portfolio_entry_point_binds_render_port_and_rejects_paid_keys(monkeypatch):
    monkeypatch.setattr(start_portfolio, "portfolio_settings", lambda: SimpleNamespace(app_env="portfolio"))
    for name, value in {"INTEL_JOB_MODE": "local", "AI_PROVIDER": "demo",
                        "EMBEDDING_PROVIDER": "disabled", "PORT": "18090"}.items():
        monkeypatch.setenv(name, value)
    calls = []
    monkeypatch.setattr(start_portfolio.uvicorn, "run", lambda *args, **kw: calls.append((args, kw)))
    start_portfolio.main()
    assert calls == [(("app.main:app",), {"host": "0.0.0.0", "port": 18090,
                                       "workers": 1, "access_log": False})]
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-forbidden-key")
    with pytest.raises(SystemExit):
        start_portfolio.main()
    assert len(calls) == 1


def test_portfolio_entry_point_sanitizes_invalid_configuration(monkeypatch):
    def invalid():
        raise ValueError("postgresql://private-secret@example.org")

    monkeypatch.setattr(start_portfolio, "portfolio_settings", invalid)
    with pytest.raises(SystemExit) as stopped:
        start_portfolio.main()
    assert "private-secret" not in str(stopped.value)
