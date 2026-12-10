"""Run only while the local Redis service is deliberately stopped."""

from uuid import uuid4

import httpx
import redis

from app.cache import connection

try:
    connection().ping()
except redis.RedisError:
    pass
else:
    raise RuntimeError("Outage check requires Redis to be stopped")
with httpx.Client(base_url="http://localhost:8000/api/v1", timeout=10) as client:
    registered = client.post(
        "/auth/register",
        json={
            "name": "Outage fixture",
            "email": f"cache-outage-{uuid4()}@example.org",
            "password": str(uuid4()),
        },
    )
    registered.raise_for_status()
    client.headers["Authorization"] = "Bearer " + registered.json()["access_token"]
    workspace = client.post("/workspaces", json={"name": "Redis outage workspace"})
    workspace.raise_for_status()
    dashboard = client.get("/workspaces/" + workspace.json()["id"] + "/dashboard")
    dashboard.raise_for_status()
    assert dashboard.json()["active_projects"] == 0
    assert (
        httpx.get("http://localhost:8000/api/v1/auth/me", timeout=5).status_code == 401
    )
    print(
        "PASS: Redis outage falls back to SQL while unauthenticated access remains denied"
    )
