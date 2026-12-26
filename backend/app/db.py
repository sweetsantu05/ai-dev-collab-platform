"""Request-scoped database sessions; migrations own table creation."""

import secrets
from collections.abc import Iterator
from functools import lru_cache
from typing import Literal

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
