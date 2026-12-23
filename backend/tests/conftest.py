"""Each test has its own database. No development database tables are truncated."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.db import Base, get_db
from app.main import app


@pytest.fixture
def session_factory(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path}/test.sqlite")

    @event.listens_for(engine, "connect")
    def fk(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    yield sessionmaker(engine, expire_on_commit=False)
    engine.dispose()


@pytest.fixture
def db(session_factory):
    with session_factory() as session:
        yield session


@pytest.fixture
def client(session_factory):
    def dependency():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = dependency
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def alice(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@example.org",
            "password": "a strong example password",
            "name": "Alice",
        },
    )
    assert response.status_code == 201, response.text
    result = response.json()
    return {**result, "headers": {"Authorization": "Bearer " + result["access_token"]}}


@pytest.fixture
def workspace_id(client, alice):
    response = client.post(
        "/api/v1/workspaces",
        json={"name": "Release engineering"},
        headers=alice["headers"],
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]
