"""Render web-service entry point for the restricted portfolio profile."""

import os

import uvicorn
from sqlalchemy.exc import SQLAlchemyError


def portfolio_settings():
    from app.db import settings

    return settings()


def main() -> None:
    try:
        config = portfolio_settings()
    except (ValueError, SQLAlchemyError, ImportError):
        # Pydantic can include input values such as DATABASE_URL in its errors.
        raise SystemExit("Invalid portfolio configuration; inspect private variables") from None
    if config.app_env != "portfolio":
        raise SystemExit("Set APP_ENV=portfolio for the portfolio entry point")
    expected = {"INTEL_JOB_MODE": "local", "AI_PROVIDER": "demo",
                "EMBEDDING_PROVIDER": "disabled"}
    if any(os.getenv(key) != value for key, value in expected.items()):
        raise SystemExit("Portfolio requires local demo processing without external AI")
    forbidden = ("REDIS_URL", "CELERY_BROKER_URL", "GITHUB_INTEGRATION_TOKEN",
                 "GITHUB_WEBHOOK_SECRET", "GITHUB_OAUTH_CLIENT_ID",
                 "GITHUB_OAUTH_CLIENT_SECRET", "GITHUB_CREDENTIAL_KEYS",
                 "OPENAI_API_KEY", "EMBEDDING_API_KEY")
    if any(os.getenv(key) for key in forbidden):
        raise SystemExit("Portfolio profile forbids optional paid/external infrastructure")
    try:
        port = int(os.environ["PORT"])
    except (KeyError, ValueError) as exc:
        raise SystemExit("Render must supply a valid PORT") from exc
    if not 1 <= port <= 65535:
        raise SystemExit("Render must supply a valid PORT")
    uvicorn.run("app.main:app", host="0.0.0.0", port=port,
                workers=1, access_log=False)


if __name__ == "__main__":
    main()
