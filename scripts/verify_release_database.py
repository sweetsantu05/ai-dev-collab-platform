"""Exercise startup and pool failures against a disposable PostgreSQL database."""

import os
import subprocess
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.db import get_db, settings
from app.main import app

READY = "/api/v1/health/ready"
LIVE = "/api/v1/health/live"


def main() -> None:
    if settings().app_env not in {"development", "test"}:
        raise SystemExit("This smoke requires a development or test deployment")
    current = make_url(settings().database_url)
    if current.get_backend_name() != "postgresql":
        raise SystemExit("This smoke requires an isolated PostgreSQL service")
    admin = create_engine(
        current.set(database="postgres"), isolation_level="AUTOCOMMIT"
    )
    name = f"devcollab_release_{uuid4().hex}"
    url = current.set(database=name)
    environment = {
        **os.environ,
        "DATABASE_URL": url.render_as_string(hide_password=False),
    }
    with admin.connect() as connection:
        connection.execute(text(f"CREATE DATABASE {name}"))
    engine = create_engine(url, pool_size=1, max_overflow=0, pool_timeout=0.2)

    def migrate(revision: str, *, check: bool = True):
        return subprocess.run(
            ["alembic", "upgrade", revision],
            env=environment,
            check=check,
            capture_output=not check,
            text=True,
        )

    def session():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_db] = session
    try:
        with TestClient(app) as client:
            assert client.get(LIVE).status_code == 200
            assert client.get(READY).status_code == 503
            migrate("180_private_channel_management")
            assert client.get(READY).status_code == 503
            with engine.begin() as connection:
                connection.execute(
                    text("CREATE TABLE project_repositories (fixture_only int)")
                )
            failed = migrate("head", check=False)
            assert failed.returncode != 0 and "already exists" in failed.stderr
            assert client.get(READY).status_code == 503
            assert client.get(LIVE).status_code == 200
            with engine.begin() as connection:
                connection.execute(text("DROP TABLE project_repositories"))
            migrate("head")
            assert client.get(READY).status_code == 200
            print(
                "PASS: blank, stale and failed migration states remain unready until upgrade succeeds"
            )

            with engine.connect():
                assert client.get(READY).status_code == 503
                response = client.post(
                    "/api/v1/auth/login",
                    json={
                        "email": "pool-test@example.org",
                        "password": "synthetic credentials",
                    },
                )
                assert response.status_code == 503
                assert response.json() == {"detail": "Database temporarily unavailable"}
                assert client.get(LIVE).status_code == 200
            assert client.get(READY).status_code == 200
            print(
                "PASS: a saturated PostgreSQL pool returns 503 and recovers when its lease is released"
            )

            engine.dispose()
            with admin.connect() as connection:
                connection.execute(
                    text(f"ALTER DATABASE {name} ALLOW_CONNECTIONS false")
                )
            assert client.get(READY).status_code == 503
            assert client.get(LIVE).status_code == 200
            with admin.connect() as connection:
                connection.execute(
                    text(f"ALTER DATABASE {name} ALLOW_CONNECTIONS true")
                )
            assert client.get(READY).status_code == 200
            print(
                "PASS: PostgreSQL connection refusal leaves liveness available and readiness recovers"
            )
    finally:
        app.dependency_overrides.pop(get_db)
        engine.dispose()
        with admin.connect() as connection:
            connection.execute(text(f"DROP DATABASE {name} WITH (FORCE)"))
        admin.dispose()


if __name__ == "__main__":
    main()
