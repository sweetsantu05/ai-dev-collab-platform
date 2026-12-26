"""Repository-specific credentials remain server-side and expire safely."""

import base64
import time

from cryptography.fernet import Fernet
from sqlalchemy import select

from app import github_routes
from app.auth import Membership
from app.github_credentials import GitHubCredential, decrypt_token, keyring, rewrap


def provider(monkeypatch):
    calls = []

    def fake(slug, route, **kwargs):
        calls.append((slug, route, kwargs))
        if route == "":
            return {"private": True, "default_branch": "main", "description": "fixture"}
        if route == "/branches":
            return [{"name": "main"}]
        if route == "/commits":
            return [{"sha": "a" * 40, "commit": {"message": "Example"}}]
        if route == "/pulls":
            return []
        if route == "/commits/main":
            return {"sha": "a" * 40, "commit": {"tree": {"sha": "b" * 40}}}
        if route == "/git/trees/" + "b" * 40:
            return {"tree": [{"type": "blob", "path": "README.md", "sha": "c" * 40, "size": 16}]}
        if route == "/git/blobs/" + "c" * 40:
            return {"encoding": "base64", "size": 16, "content": base64.b64encode(b"# Synthetic file\n").decode()}
        raise AssertionError(route)

    monkeypatch.setattr(github_routes, "github", fake)
    return calls


def setup(client, alice, workspace_id, monkeypatch):
    key = Fernet.generate_key().decode()
    monkeypatch.setenv("GITHUB_CREDENTIAL_KEYS", key)
    calls = provider(monkeypatch)
    token = "fixture-reader-" + "x" * 32
    base = f"/api/v1/workspaces/{workspace_id}/github"
    response = client.post(
        base,
        headers=alice["headers"],
        json={
            "mode": "credential",
            "slug": "example/private",
            "access_token": token,
            "expires_at": int(time.time()) + 3600,
        },
    )
    assert response.status_code == 201, response.text
    return base, response.json(), key, token, calls


def test_encrypted_connection_scope_expiry_reconnect_and_cleanup(
    client, alice, workspace_id, db, monkeypatch
):
    base, connection, _key, token, calls = setup(client, alice, workspace_id, monkeypatch)
    cid = connection["id"]
    assert connection["credential_status"] == "active"
    assert connection["credential_expires_at"] > int(time.time())
    assert token not in str(connection)
    assert token not in str(client.get(base, headers=alice["headers"]).json())
    row = db.get(GitHubCredential, cid)
    assert row and token not in row.ciphertext and decrypt_token(row) == token
    assert row.key_id == keyring()[0][0]
    assert calls and all(call[2].get("auth_token") == token for call in calls)
    assert client.get(base + "/" + cid, headers=alice["headers"]).status_code == 200
    indexed_commit, files = github_routes.source_snapshot(
        db.get(github_routes.Connection, cid), "main"
    )
    assert indexed_commit == "a" * 40 and "README.md" in files
    assert all(call[2].get("auth_token") == token for call in calls)

    other = client.post(
        "/api/v1/auth/register",
        json={"name": "Other", "email": "credential-other@example.org", "password": "a strong example password"},
    ).json()
    headers = {"Authorization": "Bearer " + other["access_token"]}
    own = client.post("/api/v1/workspaces", headers=headers, json={"name": "Other space"}).json()["id"]
    assert client.get(f"/api/v1/workspaces/{own}/github/{cid}", headers=headers).status_code == 404
    db.add(Membership(workspace_id=workspace_id, user_id=other["user"]["id"], role="developer"))
    db.commit()
    assert client.post(base, headers=headers, json={"mode": "credential", "slug": "example/other", "access_token": token, "expires_at": int(time.time()) + 3600}).status_code == 403
    assert client.post(base + "/" + cid + "/credential/revoke", headers=headers).status_code == 403

    row.expires_at = int(time.time()) - 1
    db.commit()
    assert client.post(base + "/" + cid + "/sync", headers=alice["headers"]).status_code == 403
    assert client.get(base + "/" + cid, headers=alice["headers"]).json()["credential_status"] == "expired"
    assert client.get(base + "/" + cid, headers=alice["headers"]).json()["commits"] == connection["commits"]
    replacement = "replacement-" + "y" * 32
    refreshed = client.put(
        base + "/" + cid + "/credential",
        headers=alice["headers"],
        json={"access_token": replacement, "expires_at": int(time.time()) + 7200},
    )
    assert refreshed.status_code == 200, refreshed.text
    assert refreshed.json()["credential_status"] == "active"
    assert replacement not in refreshed.text and token not in refreshed.text
    db.refresh(row)
    assert decrypt_token(row) == replacement
    assert client.post(base + "/" + cid + "/credential/revoke", headers=alice["headers"]).json()["credential_status"] == "revoked"
    assert client.post(base + "/" + cid + "/sync", headers=alice["headers"]).status_code == 403
    db.refresh(row)
    assert row.ciphertext == "" and row.key_id == ""
    assert client.delete(base + "/" + cid, headers=alice["headers"]).status_code == 204
    db.expire_all()
    assert db.get(GitHubCredential, cid) is None


def test_rotation_and_missing_key_preserve_ciphertext(client, alice, workspace_id, db, monkeypatch):
    base, connection, old_key, token, _ = setup(client, alice, workspace_id, monkeypatch)
    row = db.get(GitHubCredential, connection["id"])
    original = row.ciphertext
    new_key = Fernet.generate_key().decode()
    monkeypatch.setenv("GITHUB_CREDENTIAL_KEYS", new_key + "," + old_key)
    assert rewrap(row) is True
    db.commit()
    assert row.ciphertext != original and decrypt_token(row) == token
    assert rewrap(row) is False
    monkeypatch.setenv("GITHUB_CREDENTIAL_KEYS", new_key)
    assert client.post(base + "/" + connection["id"] + "/sync", headers=alice["headers"]).status_code == 200
    monkeypatch.setenv("GITHUB_CREDENTIAL_KEYS", old_key)
    assert client.post(base + "/" + connection["id"] + "/sync", headers=alice["headers"]).status_code == 503
    assert client.get(base + "/" + connection["id"], headers=alice["headers"]).json()["credential_status"] == "key_unavailable"
    assert db.scalar(select(GitHubCredential.ciphertext).where(GitHubCredential.connection_id == connection["id"])) == row.ciphertext


def test_credential_input_validation_and_failure_preserve_snapshot(
    client, alice, workspace_id, monkeypatch
):
    base = f"/api/v1/workspaces/{workspace_id}/github"
    invalid_token = "invalid-expired-" + "q" * 32
    invalid = client.post(base, headers=alice["headers"], json={"mode": "credential", "slug": "example/private", "access_token": invalid_token, "expires_at": int(time.time()) - 1})
    assert invalid.status_code == 422
    assert invalid_token not in invalid.text
    assert client.get(base, headers=alice["headers"]).json() == []
    monkeypatch.delenv("GITHUB_CREDENTIAL_KEYS", raising=False)
    response = client.post(base, headers=alice["headers"], json={"mode": "credential", "slug": "example/private", "access_token": "x" * 32, "expires_at": int(time.time()) + 3600})
    assert response.status_code == 503
    assert client.get(base, headers=alice["headers"]).json() == []
    base, connection, _, token, _ = setup(client, alice, workspace_id, monkeypatch)
    previous = client.get(base + "/" + connection["id"], headers=alice["headers"]).json()

    def denied(*args, **kwargs):
        from fastapi import HTTPException

        raise HTTPException(502, "GitHub request failed")

    monkeypatch.setattr(github_routes, "github", denied)
    failed = client.put(base + "/" + connection["id"] + "/credential", headers=alice["headers"], json={"access_token": "z" * 32, "expires_at": int(time.time()) + 7200})
    assert failed.status_code == 502
    current = client.get(base + "/" + connection["id"], headers=alice["headers"]).json()
    assert current["commits"] == previous["commits"]
    assert token not in str(current)
