"""Synthetic SMTP assertions; no external message leaves this process."""

import smtplib
import time
from typing import ClassVar

from sqlalchemy import select

from app import mail_outbox
from app.auth import Challenge
from app.db import settings
from app.mail_models import MailOutbox


class FakeSMTP:
    messages: ClassVar[list] = []
    fail = False

    def __init__(self, host, port, timeout):
        assert (host, port, timeout) == ("smtp.example.test", 587, 10)
        self.tls = False

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def starttls(self, context):
        assert context.verify_mode
        self.tls = True

    def send_message(self, message):
        assert self.tls
        if self.fail:
            raise smtplib.SMTPException("private SMTP server details must not persist")
        self.messages.append(message)


def setup_smtp(monkeypatch, session_factory):
    monkeypatch.setattr(settings(), "mail_capture_dir", None)
    monkeypatch.setattr(settings(), "smtp_host", "smtp.example.test")
    monkeypatch.setattr(settings(), "smtp_from", "mail@example.test")
    monkeypatch.setattr(settings(), "smtp_username", None)
    monkeypatch.setattr(settings(), "smtp_password", None)
    monkeypatch.setattr(mail_outbox, "SessionLocal", session_factory)
    monkeypatch.setattr(mail_outbox.smtplib, "SMTP", FakeSMTP)
    FakeSMTP.messages = []
    FakeSMTP.fail = False


def register(client, email):
    response = client.post("/api/v1/auth/register", json={
        "email": email, "name": "Mail User",
        "password": "a sufficiently long password",
    })
    assert response.status_code == 201, response.text


def test_verification_mail_is_encrypted_and_single_use(client, session_factory, monkeypatch):
    setup_smtp(monkeypatch, session_factory)
    register(client, "mail-user@example.org")
    with session_factory() as db:
        row = db.scalar(select(MailOutbox))
        assert row is not None and row.status == "queued"
        assert "mail-user@example.org" not in row.encrypted_payload
        assert db.scalar(select(Challenge)) is not None
        mail_id = row.id
    mail_outbox.process.run(mail_id)
    assert len(FakeSMTP.messages) == 1
    message = FakeSMTP.messages[0]
    assert message["To"] == "mail-user@example.org"
    assert "text/html" in str(message)
    plain = message.get_body(preferencelist=("plain",)).get_content()
    token = plain.split("One-time token: ", 1)[1].splitlines()[0]
    assert client.post("/api/v1/auth/verify", json={"token": token}).status_code == 204
    assert client.post("/api/v1/auth/verify", json={"token": token}).status_code == 400
    mail_outbox.process.run(mail_id)
    assert len(FakeSMTP.messages) == 1
    with session_factory() as db:
        row = db.get(MailOutbox, mail_id)
        assert row.status == "sent" and row.encrypted_payload == ""


def test_mail_failure_retries_and_redacts(client, session_factory, monkeypatch):
    setup_smtp(monkeypatch, session_factory)
    register(client, "retry-user@example.org")
    with session_factory() as db:
        mail_id = db.scalar(select(MailOutbox.id))
    FakeSMTP.fail = True
    for attempt in range(1, 4):
        mail_outbox.process.run(mail_id)
        with session_factory.begin() as db:
            row = db.get(MailOutbox, mail_id)
            assert row.attempt == attempt
            assert row.status == ("failed" if attempt == 3 else "queued")
            assert row.error == "SMTP delivery unavailable"
            assert "private" not in row.error
            if attempt == 3:
                assert row.encrypted_payload == ""
            if attempt < 3:
                assert row.dispatch_after > int(time.time())
                row.dispatch_after = 0
    assert not FakeSMTP.messages


def test_reset_and_canceled_invitation(client, alice, workspace_id, session_factory, monkeypatch):
    setup_smtp(monkeypatch, session_factory)
    email = alice["user"]["email"]
    unknown = client.post("/api/v1/auth/password/forgot", json={"email": "unknown@example.org"})
    known = client.post("/api/v1/auth/password/forgot", json={"email": email})
    assert unknown.status_code == known.status_code == 202
    assert unknown.json() == known.json()
    invitation = client.post(
        f"/api/v1/workspaces/{workspace_id}/invitations",
        headers=alice["headers"],
        json={"email": "invited@example.org", "role": "viewer"},
    )
    assert invitation.status_code == 201
    with session_factory() as db:
        rows = {row.purpose: row.id for row in db.scalars(select(MailOutbox))}
    client.delete(
        f"/api/v1/workspaces/{workspace_id}/invitations/{invitation.json()['id']}",
        headers=alice["headers"],
    )
    mail_outbox.process.run(rows["invitation"])
    assert not FakeSMTP.messages
    with session_factory() as db:
        canceled = db.get(MailOutbox, rows["invitation"])
        assert canceled.status == "failed" and canceled.encrypted_payload == ""
    mail_outbox.process.run(rows["reset"])
    assert len(FakeSMTP.messages) == 1
    assert "Reset" in FakeSMTP.messages[0]["Subject"]


def test_reconcile_dispatches_due_mail_and_recovers_lease(client, session_factory, monkeypatch):
    setup_smtp(monkeypatch, session_factory)
    register(client, "queue-user@example.org")
    dispatched = []
    monkeypatch.setattr(mail_outbox.process, "apply_async", lambda args, retry: dispatched.append(args[0]))
    mail_outbox.reconcile.run()
    with session_factory.begin() as db:
        row = db.scalar(select(MailOutbox))
        assert dispatched == [row.id]
        row.status = "running"
        row.attempt = 1
        row.lease_until = 0
    mail_outbox.reconcile.run()
    with session_factory() as db:
        row = db.scalar(select(MailOutbox))
        assert row.status == "queued" and row.error == "SMTP delivery interrupted"
        assert dispatched == [row.id, row.id]


def test_production_requires_smtp_and_persistent_signing_key():
    import pytest
    from pydantic import SecretStr, ValidationError

    from app.db import Settings

    production = {
        "app_env": "production",
        "database_url": "postgresql://test:test@localhost/test",
        "frontend_origin": "https://devcollab.example.org",
        "jwt_secret": SecretStr("x" * 40),
    }
    with pytest.raises(ValidationError, match="SMTP_HOST and SMTP_FROM"):
        Settings(**production)
    with pytest.raises(ValidationError, match="single email address"):
        Settings(**production, smtp_host="smtp.example.org", smtp_from="a@example.org\nBcc: attacker@example.org")
    configured = Settings(**production, smtp_host="smtp.example.org", smtp_from="mail@example.org")
    assert configured.smtp_port == 587


def test_terminal_mail_metadata_expires_after_retention(session_factory, monkeypatch):
    monkeypatch.setattr(mail_outbox, "SessionLocal", session_factory)
    with session_factory.begin() as db:
        db.add(MailOutbox(event_key="old-delivery", recipient="old@example.org",
                          purpose="verify", encrypted_payload="", status="sent",
                          dispatch_after=int(time.time()) - mail_outbox.TERMINAL_RETENTION_SECONDS - 1))
    mail_outbox.reconcile.run()
    with session_factory() as db:
        assert db.scalar(select(MailOutbox.id)) is None
