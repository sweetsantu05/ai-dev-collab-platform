"""Encrypted, repository-bound GitHub read credentials."""

import hashlib
import os
import time

from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException
from sqlalchemy import BigInteger, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class GitHubCredential(Base):
    __tablename__ = "github_credentials"
    connection_id: Mapped[str] = mapped_column(
        ForeignKey("github_connections.id", ondelete="CASCADE"), primary_key=True
    )
    ciphertext: Mapped[str] = mapped_column(String(2048))
    key_id: Mapped[str] = mapped_column(String(16))
    expires_at: Mapped[int] = mapped_column(BigInteger)
    revoked: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[int] = mapped_column(BigInteger, default=lambda: int(time.time()))


def keyring() -> list[tuple[str, Fernet]]:
    raw = os.getenv("GITHUB_CREDENTIAL_KEYS", "")
    keys = [value.strip() for value in raw.split(",") if value.strip()]
    if not 1 <= len(keys) <= 4 or len(keys) != len(set(keys)):
        raise HTTPException(503, "GitHub credential encryption is not configured")
    result = []
    try:
        for key in keys:
            result.append((hashlib.sha256(key.encode()).hexdigest()[:16], Fernet(key)))
    except (ValueError, TypeError) as exc:
        raise HTTPException(503, "GitHub credential encryption is not configured") from exc
    return result


def encrypt_token(token: str) -> tuple[str, str]:
    key_id, cipher = keyring()[0]
    return cipher.encrypt(token.encode()).decode(), key_id


def decrypt_token(row: GitHubCredential, *, check_expiry: bool = True) -> str:
    if row.revoked or (check_expiry and row.expires_at <= int(time.time())):
        raise HTTPException(403, "Repository credential is expired or revoked")
    for key_id, cipher in keyring():
        if key_id == row.key_id:
            try:
                return cipher.decrypt(row.ciphertext.encode()).decode()
            except (InvalidToken, UnicodeDecodeError) as exc:
                raise HTTPException(503, "Repository credential cannot be decrypted") from exc
    raise HTTPException(503, "Repository credential encryption key is unavailable")


def rewrap(row: GitHubCredential) -> bool:
    current = keyring()[0][0]
    if row.key_id == current:
        return False
    token = decrypt_token(row, check_expiry=False)
    row.ciphertext, row.key_id = encrypt_token(token)
    return True
