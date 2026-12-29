"""Bounded synthetic PostgreSQL API timing sample; run inside a test API container.

Example: docker compose exec -T backend python - < scripts/measure_v1_baseline.py
"""

import os
from concurrent.futures import ThreadPoolExecutor
from statistics import median
from time import perf_counter
from urllib.parse import urlsplit
from uuid import uuid4

import httpx

from app.db import settings

root = os.getenv("V1_BASE_URL", "http://localhost:8000/api/v1").rstrip("/")
if settings().app_env not in {"development", "test"} or urlsplit(root).hostname not in {
    "localhost", "127.0.0.1",
}:
    raise SystemExit("Run only against a local development or test API")

with httpx.Client(base_url=root, timeout=30) as client:
    def checked(method, path, expected=200, **kwargs):
        response = client.request(method, path, **kwargs)
        assert response.status_code == expected, (path, response.status_code)
        return response.json()

    account = checked("POST", "/auth/register", 201, json={
        "name": "Synthetic load sample",
        "email": f"load-{uuid4()}@example.org",
        "password": str(uuid4()),
    })
    client.headers["Authorization"] = "Bearer " + account["access_token"]
    workspace = checked("POST", "/workspaces", 201, json={"name": "Load sample"})
    base = f"/workspaces/{workspace['id']}"
    project = checked("POST", base + "/projects", 201,
                      json={"name": "Load sample", "key": "LOAD"})
    issues = base + "/projects/" + project["id"] + "/issues"
    identifiers = set()
    for index in range(120):
        item = checked("POST", issues, 201, json={"title": f"Sample issue {index:03d}"})
        identifiers.add(item["identifier"])
    assert len(identifiers) == 120

    workloads = {
        "second issue page (50/120)": (issues + "?limit=50&offset=50", lambda body: len(body) == 50),
        "project analytics (120 issues)": (
            base + "/analytics?project_id=" + project["id"],
            lambda body: sum(body["issue_states"].values()) == 120,
        ),
    }
    for name, (path, valid) in workloads.items():
        assert valid(checked("GET", path))

        def sample(_, path=path, valid=valid, name=name):
            started = perf_counter()
            result = checked("GET", path)
            duration_ms = (perf_counter() - started) * 1000
            assert valid(result), name
            return duration_ms

        started = perf_counter()
        with ThreadPoolExecutor(max_workers=4) as pool:
            samples = sorted(pool.map(sample, range(24)))
        total = perf_counter() - started
        p95 = samples[22]
        print(f"{name}: n=24, clients=4, median={median(samples):.2f} ms, "
              f"p95={p95:.2f} ms, observed_rate={24 / total:.1f}/s")
