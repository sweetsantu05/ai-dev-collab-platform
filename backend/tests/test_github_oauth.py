"""Synthetic GitHub identity linking never calls a real provider."""

import json
from contextlib import contextmanager
from urllib.parse import parse_qs, urlparse

import httpx
from fastapi import HTTPException
from sqlalchemy import select

from app import github_oauth
from app.auth import LoginSession
from app.db import settings

BASE = "/api/v1/github/oauth"


def configure(monkeypatch):
    monkeypatch.setenv("GITHUB_OAUTH_CLIENT_ID", "Iv1." + "fixture")
    monkeypatch.setenv("GITHUB_OAUTH_CLIENT_SECRET", "x" * 32)
    monkeypatch.setenv(
        "GITHUB_OAUTH_REDIRECT_URI",
        settings().frontend_origin.rstrip("/") + github_oauth.CALLBACK,
    )


def begin(client, headers):
    response = client.post(BASE + "/start", headers=headers)
    assert response.status_code == 200, response.text
    url = urlparse(response.json()["authorization_url"])
    assert url.scheme == "https" and url.netloc == "github.com"
    query = parse_qs(url.query, keep_blank_values=True)
    assert query["scope"] == [""]
    assert query["code_challenge_method"] == ["S256"]
    assert len(query["code_challenge"][0]) == 43
    return query["state"][0]


def test_identity_link_reconnect_unlink_and_replay(client, alice, monkeypatch):
    configure(monkeypatch)
    called = []

    def exchange(code, verifier):
        called.append((code, verifier))
        return (12345, "example-user")

    monkeypatch.setattr(github_oauth, "exchange_identity", exchange)
    assert client.get(BASE + "/status", headers=alice["headers"]).json()["linked"] is False
    state = begin(client, alice["headers"])
    callback = client.get(BASE + "/callback", params={"state": state, "code": "demo-code"}, follow_redirects=False)
    assert callback.status_code == 303
    assert callback.headers["location"] == settings().frontend_origin + "/repositories?github=connected"
    assert len(called) == 1 and called[0][0] == "demo-code"
    status = client.get(BASE + "/status", headers=alice["headers"]).json()
    assert status == {
        "configured": True,
        "linked": True,
        "login": "example-user",
        "github_user_id": 12345,
        "repository_access": False,
    }
    assert client.get(BASE + "/callback", params={"state": state, "code": "again"}).status_code == 400
    assert len(called) == 1
    state = begin(client, alice["headers"])
    assert client.get(BASE + "/callback", params={"state": state, "code": "again"}, follow_redirects=False).status_code == 303
    assert client.delete(BASE + "/status", headers=alice["headers"]).status_code == 204
    assert client.get(BASE + "/status", headers=alice["headers"]).json()["linked"] is False


def test_state_cookie_expiry_denial_missing_code_and_session_revoke(
    client, alice, db, monkeypatch
):
    configure(monkeypatch)
    monkeypatch.setattr(github_oauth, "exchange_identity", lambda *_: (123, "demo"))
    assert client.post(BASE + "/start").status_code == 401
    state = begin(client, alice["headers"])
    assert client.get(BASE + "/callback", params={"state": "x" * 30, "code": "a"}).status_code == 400
    client.cookies.delete(github_oauth.COOKIE)
    assert client.get(BASE + "/callback", params={"state": state, "code": "a"}).status_code == 400
    state = begin(client, alice["headers"])
    assert client.get(BASE + "/callback", params={"state": state}).status_code == 400
    assert client.get(BASE + "/callback", params={"state": state, "code": "a"}).status_code == 400
    state = begin(client, alice["headers"])
    row = db.get(github_oauth.OAuthState, github_oauth.digest(state))
    row.expires = 1
    db.commit()
    assert client.get(BASE + "/callback", params={"state": state, "code": "a"}).status_code == 400
    state = begin(client, alice["headers"])
    row = db.get(github_oauth.OAuthState, github_oauth.digest(state))
    db.get(LoginSession, row.session_id).revoked = True
    db.commit()
    assert client.get(BASE + "/callback", params={"state": state, "code": "a"}).status_code == 401


def test_link_conflict_and_provider_failure_consume_state(client, alice, db, monkeypatch):
    configure(monkeypatch)
    other = client.post(
        "/api/v1/auth/register",
        json={"email": "oauth-other@example.org", "name": "Other", "password": "a strong example password"},
    ).json()
    other_headers = {"Authorization": "Bearer " + other["access_token"]}
    monkeypatch.setattr(github_oauth, "exchange_identity", lambda *_: (44, "same-user"))
    state = begin(client, alice["headers"])
    assert client.get(BASE + "/callback", params={"state": state, "code": "a"}, follow_redirects=False).status_code == 303
    state = begin(client, other_headers)
    assert client.get(BASE + "/callback", params={"state": state, "code": "b"}).status_code == 409
    assert db.scalar(select(github_oauth.GitHubIdentity).where(github_oauth.GitHubIdentity.user_id == other["user"]["id"])) is None
    state = begin(client, other_headers)

    def rejected(*_):
        from fastapi import HTTPException

        raise HTTPException(502, "GitHub identity authorization failed")

    monkeypatch.setattr(github_oauth, "exchange_identity", rejected)
    assert client.get(BASE + "/callback", params={"state": state, "code": "bad"}).status_code == 502
    assert client.get(BASE + "/callback", params={"state": state, "code": "again"}).status_code == 400
    assert db.scalar(select(github_oauth.OAuthState).where(github_oauth.OAuthState.state_hash == github_oauth.digest(state))) is None


def test_configuration_and_provider_contract(client, alice, monkeypatch):
    configure(monkeypatch)
    monkeypatch.setenv("GITHUB_OAUTH_REDIRECT_URI", "https://example.org/redirect")
    assert client.post(BASE + "/start", headers=alice["headers"]).status_code == 503
    monkeypatch.setenv("GITHUB_OAUTH_REDIRECT_URI", settings().frontend_origin + github_oauth.CALLBACK)
    for status, body in (
        (302, b"{}"),
        (200, b"not-json"),
        (200, b"{" + b"x" * 17000 + b"}"),
    ):
        response = httpx.Response(status, content=body)
        try:
            github_oauth.read_json(response)
            assert False, "invalid provider response was accepted"
        except HTTPException as exc:
            assert exc.status_code == 502


def test_exchange_uses_fixed_hosts_and_rejects_broad_scope(monkeypatch):
    configure(monkeypatch)
    calls = []
    bodies = [
        {"access_token": "synthetic-token", "scope": "", "token_type": "bearer"},
        {"id": 789, "login": "fixture-login", "email": "unverified@example.org"},
    ]

    @contextmanager
    def provider(method, url, **kwargs):
        calls.append((method, url, kwargs))
        yield httpx.Response(200, content=json.dumps(bodies.pop(0)).encode())

    monkeypatch.setattr(github_oauth.httpx, "stream", provider)
    assert github_oauth.exchange_identity("sample-code", "sample-verifier") == (789, "fixture-login")
    assert [call[1] for call in calls] == [
        "https://github.com/login/oauth/access_token",
        "https://api.github.com/user",
    ]
    assert all(call[2]["follow_redirects"] is False for call in calls)
    assert calls[0][2]["data"]["code_verifier"] == "sample-verifier"
    bodies[:] = [{"access_token": "synthetic-token", "scope": "repo", "token_type": "bearer"}]
    try:
        github_oauth.exchange_identity("sample-code", "sample-verifier")
        assert False, "broad OAuth scope was accepted"
    except HTTPException as exc:
        assert exc.status_code == 502
    assert len(bodies) == 0
