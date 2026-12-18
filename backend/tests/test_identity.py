import json

from app import auth
from app.auth import COOKIE
from app.db import settings

AUTH = "/api/v1/auth/"
CSRF = {"X-Requested-With": "DevCollab"}


def test_rotate_replay_and_revoke(client, alice):
    original = client.cookies.get(COOKIE)
    assert client.post(AUTH + "refresh").status_code == 403
    rotated = client.post(AUTH + "refresh", headers=CSRF)
    assert rotated.status_code == 200
    assert client.cookies.get(COOKIE) != original
    client.cookies.clear()
    client.cookies.set(COOKIE, original)
    assert client.post(AUTH + "refresh", headers=CSRF).status_code == 401
    assert client.get(AUTH + "me", headers=alice["headers"]).status_code == 401


def test_profile_and_logout(client, alice):
    header = alice["headers"]
    assert (
        client.patch(AUTH + "me", json={"name": "Al"}, headers=header).json()["name"]
        == "Al"
    )
    assert (
        client.get(
            AUTH + "me", headers={"Authorization": header["Authorization"] + "Z"}
        ).status_code
        == 401
    )
    assert client.post(AUTH + "logout", headers=CSRF).status_code == 204
    assert client.get(AUTH + "me", headers=header).status_code == 401


def test_password_reset_single_use(client, alice, monkeypatch, tmp_path):
    monkeypatch.setattr(settings(), "mail_capture_dir", str(tmp_path))
    responses = [
        client.post(AUTH + "password/forgot", json={"email": mail})
        for mail in ("unknown@example.org", alice["user"]["email"])
    ]
    assert responses[0].json() == responses[1].json()
    token = json.loads(next(tmp_path.glob("*.json")).read_text())["token"]
    payload = {"token": token, "password": "entirely different password"}
    assert client.post(AUTH + "password/reset", json=payload).status_code == 204
    assert client.post(AUTH + "password/reset", json=payload).status_code == 400
    assert client.get(AUTH + "me", headers=alice["headers"]).status_code == 401
    assert (
        client.post(
            AUTH + "login",
            json={"email": alice["user"]["email"], "password": payload["password"]},
        ).status_code
        == 200
    )


def test_workspace_access_and_invitation(
    client, alice, workspace_id, tmp_path, monkeypatch
):
    base = f"/api/v1/workspaces/{workspace_id}"
    monkeypatch.setattr(settings(), "mail_capture_dir", str(tmp_path))
    bob = client.post(
        AUTH + "register",
        json={
            "email": "bob@example.org",
            "name": "Bob",
            "password": "my example password!",
        },
    ).json()
    headers = {"Authorization": "Bearer " + bob["access_token"]}
    assert client.get(base + "/members", headers=headers).status_code == 404
    inv = client.post(
        base + "/invitations",
        headers=alice["headers"],
        json={"email": "bob@example.org", "role": "viewer"},
    ).json()
    accept = "/api/v1/invitations/" + inv["id"] + "/accept"
    assert client.post(accept, headers=headers).status_code == 403
    token = json.loads(next(tmp_path.glob("*.json")).read_text())["token"]
    assert client.post(AUTH + "verify", json={"token": token}).status_code == 204
    assert client.post(accept, headers=headers).status_code == 200
    assert (
        client.patch(base, headers=headers, json={"name": "Hijack"}).status_code == 403
    )
    assert (
        client.delete(
            base + "/members/" + alice["user"]["id"], headers=alice["headers"]
        ).status_code
        == 403
    )
    assert (
        client.post(
            base + "/ownership/" + bob["user"]["id"], headers=alice["headers"]
        ).status_code
        == 204
    )
    assert client.delete(base, headers=alice["headers"]).status_code == 403
    assert client.delete(base, headers=headers).status_code == 204
    assert client.get(base + "/members", headers=headers).status_code == 404


def test_rate_limit_and_invalid_password(client, alice, monkeypatch):
    timestamp = auth.now() // 300 * 300 + 1
    monkeypatch.setattr(auth, "now", lambda: timestamp)
    credentials = {"email": alice["user"]["email"], "password": "incorrect"}
    for _ in range(20):
        response = client.post(AUTH + "login", json=credentials)
        assert response.status_code == 401
    limited = client.post(AUTH + "login", json=credentials)
    assert limited.status_code == 429
    assert limited.headers["Retry-After"] == "299"

    timestamp += 299
    assert client.post(AUTH + "login", json=credentials).status_code == 401


def test_password_change_invalidates_every_login(client, alice):
    second = client.post(
        AUTH + "login",
        json={"email": alice["user"]["email"], "password": "a strong example password"},
    ).json()
    second_header = {"Authorization": "Bearer " + second["access_token"]}
    headers = alice["headers"]
    before = client.get(AUTH + "sessions", headers=headers).json()
    assert len(before) == 2
    assert sum(row["current"] for row in before) == 1
    assert (
        client.post(
            AUTH + "password/change",
            headers=headers,
            json={"old_password": "wrong", "new_password": "a replacement password"},
        ).status_code
        == 400
    )
    assert client.get(AUTH + "me", headers=second_header).status_code == 200
    assert (
        client.post(
            AUTH + "password/change",
            headers=headers,
            json={
                "old_password": "a strong example password",
                "new_password": "a replacement password",
            },
        ).status_code
        == 204
    )
    for header in (headers, second_header):
        assert client.get(AUTH + "me", headers=header).status_code == 401
    assert (
        client.post(
            AUTH + "login",
            json={
                "email": alice["user"]["email"],
                "password": "a strong example password",
            },
        ).status_code
        == 401
    )
    assert (
        client.post(
            AUTH + "login",
            json={
                "email": alice["user"]["email"],
                "password": "a replacement password",
            },
        ).status_code
        == 200
    )


def test_session_revocation_cannot_target_another_account(client, alice):
    other = client.post(
        AUTH + "register",
        json={
            "email": "sessions@example.org",
            "name": "Other",
            "password": "a separate strong password",
        },
    ).json()
    oh = {"Authorization": "Bearer " + other["access_token"]}
    target = client.get(AUTH + "sessions", headers=oh).json()[0]["id"]
    assert (
        client.delete(AUTH + "sessions/" + target, headers=alice["headers"]).status_code
        == 204
    )
    assert client.get(AUTH + "me", headers=oh).status_code == 200
    assert client.delete(AUTH + "sessions/" + target, headers=oh).status_code == 204
    assert client.get(AUTH + "me", headers=oh).status_code == 401


def test_cookie_mutations_reject_foreign_origin_and_require_it_in_production(
    client, alice, monkeypatch
):
    for endpoint in ("refresh", "logout"):
        assert (
            client.post(
                AUTH + endpoint, headers={**CSRF, "Origin": "https://untrusted.example"}
            ).status_code
            == 403
        )
    assert client.get(AUTH + "me", headers=alice["headers"]).status_code == 200
    monkeypatch.setattr(settings(), "app_env", "production")
    assert client.post(AUTH + "refresh", headers=CSRF).status_code == 403
    trusted = {**CSRF, "Origin": settings().frontend_origin}
    assert client.post(AUTH + "refresh", headers=trusted).status_code == 200
    assert client.post(AUTH + "logout", headers=trusted).status_code == 204
