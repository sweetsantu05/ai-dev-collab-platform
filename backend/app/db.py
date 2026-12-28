"""Request-scoped database sessions; migrations own table creation."""

import secrets
from collections.abc import Iterator
from functools import lru_cache
from typing import Literal

from email_validator import EmailNotValidError, validate_email
from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Settings(BaseSettings):
    database_url: str = "sqlite:///./devcollab.db"
    jwt_secret: SecretStr | None = None
    app_env: Literal["development", "test", "production"] = "development"
    frontend_origin: str = "http://localhost:5173"
    mail_capture_dir: str | None = None
    smtp_host: str | None = None
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    smtp_from: str | None = None
    assistant_request_retention_days: int = Field(default=0, ge=0, le=3650)
    assistant_max_active_requests: int = Field(default=8, ge=1, le=20)

    @model_validator(mode="after")
    def validate_security(self):
        if self.app_env == "production":
            if not self.jwt_secret or not self.frontend_origin.startswith("https://"):
                raise ValueError(
                    "Production requires JWT_SECRET and an HTTPS FRONTEND_ORIGIN"
                )
            if self.mail_capture_dir or not self.database_url.startswith("postgresql"):
                raise ValueError(
                    "Production requires PostgreSQL and disables local mail capture"
                )
            if not self.smtp_host or not self.smtp_from:
                raise ValueError("Production requires SMTP_HOST and SMTP_FROM")
        if bool(self.smtp_username) != bool(self.smtp_password):
            raise ValueError("SMTP_USERNAME and SMTP_PASSWORD must be configured together")
        if bool(self.smtp_host) != bool(self.smtp_from):
            raise ValueError("SMTP_HOST and SMTP_FROM must be configured together")
        if self.smtp_host and not self.jwt_secret:
            raise ValueError("SMTP delivery requires a persistent JWT_SECRET")
        if self.smtp_from:
            try:
                if validate_email(self.smtp_from, check_deliverability=False).normalized != self.smtp_from:
                    raise ValueError("SMTP_FROM must be a canonical email address")
            except EmailNotValidError as exc:
                raise ValueError("SMTP_FROM must be a single email address") from exc
        if self.smtp_host and any(c.isspace() for c in self.smtp_host):
            raise ValueError("SMTP_HOST must be a hostname")
        if self.jwt_secret and len(self.jwt_secret.get_secret_value()) < 32:
            raise ValueError("JWT_SECRET must contain at least 32 characters")
        return self


@lru_cache
def settings() -> Settings:
    return Settings()


class Base(DeclarativeBase):
    pass


engine = create_engine(
    settings().database_url, pool_pre_ping=True, hide_parameters=True
)
if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def enforce_foreign_keys(connection, record):
        connection.execute("PRAGMA foreign_keys=ON")


SessionLocal = sessionmaker(engine, expire_on_commit=False)
configured_jwt_secret = settings().jwt_secret
jwt_key = (
    configured_jwt_secret.get_secret_value()
    if configured_jwt_secret
    else secrets.token_urlsafe(48)
)


def get_db() -> Iterator[Session]:
    with SessionLocal() as db:
        yield db
