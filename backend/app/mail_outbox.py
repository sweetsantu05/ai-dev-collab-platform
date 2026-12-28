"""Encrypted transactional mail with bounded at-least-once SMTP delivery."""

import base64
import hashlib
import html
import smtplib
import ssl
import time
from email.message import EmailMessage
from urllib.parse import urljoin

from cryptography.fernet import Fernet, InvalidToken
from kombu.exceptions import OperationalError
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from .db import SessionLocal, jwt_key, settings
from .intel import celery_app
from .mail_models import MailOutbox

MAX_ATTEMPTS = 3
LEASE_SECONDS = 60
TERMINAL_RETENTION_SECONDS = 30 * 86400


def cipher() -> Fernet:
    # The API, worker and scheduler must share the persistent signing secret.
    key = base64.urlsafe_b64encode(hashlib.sha256(jwt_key.encode()).digest())
    return Fernet(key)


def queue(db: Session, recipient: str, purpose: str, value: str, event_key: str) -> None:
    """Add mail within the caller's transaction; rollback removes the delivery too."""
    db.add(MailOutbox(
        event_key=event_key,
        recipient=recipient,
        purpose=purpose,
        encrypted_payload=cipher().encrypt(value.encode()).decode(),
        dispatch_after=int(time.time()),
    ))


def content(purpose: str, value: str) -> tuple[str, str, str]:
    origin = settings().frontend_origin.rstrip("/") + "/"
    if purpose == "verify":
        subject = "Verify your DevCollab email"
        link = urljoin(origin, "verify-email")
        instruction = "Enter this one-time token. It expires in 30 minutes."
    elif purpose == "reset":
        subject = "Reset your DevCollab password"
        link = urljoin(origin, "reset-password")
        instruction = "Enter this one-time token. It expires in 30 minutes. If you did not request this, ignore this email."
    elif purpose == "invitation":
        subject = "You have a DevCollab workspace invitation"
        link = urljoin(origin, "workspaces")
        instruction = "Sign in with this email to review your invitation. Verify your email before accepting."
    else:
        raise ValueError("Unsupported mail purpose")
    label = "One-time token" if purpose != "invitation" else "Invitation reference"
    body = f"Open {link}\n{instruction}\n{label}: {value}"
    # No token in a URL: access logs, browser history and referrer headers stay token-free.
    html_body = (
        '<div style="max-width:560px;margin:auto;padding:24px;font:16px/1.5 system-ui,sans-serif">'
        f"<h1>{html.escape(subject)}</h1><p>{html.escape(instruction)}</p>"
        f'<p><a href="{html.escape(link, quote=True)}">Open DevCollab</a></p>'
        f"<p>{label}: <code>{html.escape(value)}</code></p></div>"
    )
    return subject, body, html_body


def deliver(row: MailOutbox) -> None:
    config = settings()
    if not config.smtp_host or not config.smtp_from:
        raise RuntimeError("SMTP is not configured")
    value = cipher().decrypt(row.encrypted_payload.encode()).decode()
    subject, plain, rich = content(row.purpose, value)
    message = EmailMessage()
    message["From"] = config.smtp_from
    message["To"] = row.recipient
    message["Subject"] = subject
    message.set_content(plain)
    message.add_alternative(rich, subtype="html")
    password = config.smtp_password.get_secret_value() if config.smtp_password else None
    tls_context = ssl.create_default_context()
    server: smtplib.SMTP
    if config.smtp_port == 465:
        server = smtplib.SMTP_SSL(config.smtp_host, config.smtp_port, timeout=10,
                                  context=tls_context)
    else:
        server = smtplib.SMTP(config.smtp_host, config.smtp_port, timeout=10)
    with server:
        if config.smtp_port != 465:
            server.starttls(context=tls_context)
        if config.smtp_username and password:
            server.login(config.smtp_username, password)
        server.send_message(message)


def still_eligible(db: Session, row: MailOutbox) -> bool:
    """Do not deliver a canceled invitation or consumed/expired challenge."""
    from .auth import Challenge, Invitation, digest

    value = cipher().decrypt(row.encrypted_payload.encode()).decode()
    if row.purpose == "invitation":
        return db.scalar(select(Invitation.id).where(
            Invitation.id == value, Invitation.expires > int(time.time())
        )) is not None
    return db.scalar(select(Challenge.token_hash).where(
        Challenge.token_hash == digest(value), Challenge.purpose == row.purpose,
        Challenge.expires > int(time.time())
    )) is not None


@celery_app.task(name="devcollab.deliver_mail", soft_time_limit=35, time_limit=45)
def process(mail_id: str) -> None:
    timestamp = int(time.time())
    with SessionLocal.begin() as db:
        claimed = db.execute(
            update(MailOutbox)
            .where(MailOutbox.id == mail_id, MailOutbox.status == "queued",
                   MailOutbox.dispatch_after <= timestamp, MailOutbox.attempt < MAX_ATTEMPTS)
            .values(status="running", attempt=MailOutbox.attempt + 1,
                    lease_until=timestamp + LEASE_SECONDS, error=None)
            .returning(MailOutbox.attempt)
        ).scalar_one_or_none()
    if claimed is None:
        return
    try:
        with SessionLocal() as db:
            row = db.get(MailOutbox, mail_id)
            if row is None or row.status != "running" or row.attempt != claimed:
                return
            if not still_eligible(db, row):
                with SessionLocal.begin() as update_db:
                    update_db.execute(update(MailOutbox).where(
                        MailOutbox.id == mail_id, MailOutbox.status == "running",
                        MailOutbox.attempt == claimed
                    ).values(status="failed", lease_until=None, encrypted_payload="",
                             error="Delivery is no longer eligible"))
                return
            deliver(row)
    except (smtplib.SMTPException, OSError, InvalidToken, RuntimeError, ValueError):
        # SMTP exceptions can contain recipient, host or credential data: store a category only.
        with SessionLocal.begin() as db:
            db.execute(
                update(MailOutbox)
                .where(MailOutbox.id == mail_id, MailOutbox.status == "running",
                       MailOutbox.attempt == claimed)
                .values(status="failed" if claimed >= MAX_ATTEMPTS else "queued",
                        dispatch_after=int(time.time()) + 60 * (2 ** (claimed - 1)),
                        lease_until=None, error="SMTP delivery unavailable",
                        **({"encrypted_payload": ""} if claimed >= MAX_ATTEMPTS else {}))
            )
        return
    with SessionLocal.begin() as db:
        db.execute(
            update(MailOutbox)
            .where(MailOutbox.id == mail_id, MailOutbox.status == "running",
                   MailOutbox.attempt == claimed)
            .values(status="sent", lease_until=None, encrypted_payload="", error=None)
        )


@celery_app.task(name="devcollab.reconcile_mail_outbox")
def reconcile() -> None:
    timestamp = int(time.time())
    with SessionLocal.begin() as db:
        db.execute(delete(MailOutbox).where(
            MailOutbox.status.in_(("sent", "failed")),
            MailOutbox.dispatch_after < timestamp - TERMINAL_RETENTION_SECONDS,
        ))
        expired = list(db.scalars(
            select(MailOutbox).where(MailOutbox.status == "running",
                                     MailOutbox.lease_until <= timestamp)
            .order_by(MailOutbox.lease_until, MailOutbox.id).limit(30)
            .with_for_update(skip_locked=True)
        ))
        for row in expired:
            row.status = "failed" if row.attempt >= MAX_ATTEMPTS else "queued"
            if row.attempt >= MAX_ATTEMPTS:
                row.encrypted_payload = ""
            row.dispatch_after = timestamp
            row.lease_until = None
            row.error = "SMTP delivery interrupted"
        db.flush()
        due = list(db.scalars(
            select(MailOutbox.id)
            .where(MailOutbox.status == "queued", MailOutbox.dispatch_after <= timestamp)
            .order_by(MailOutbox.dispatch_after, MailOutbox.id).limit(30)
            .with_for_update(skip_locked=True)
        ))
    for mail_id in due:
        try:
            process.apply_async(args=[mail_id], retry=False)
        except OperationalError:
            # The row remains queued for the next reconciliation tick.
            return
