"""Verify local Compose monitoring without printing credentials or changing proxy policy."""

import os
from pathlib import Path
import subprocess

import httpx
from dotenv import dotenv_values

root = Path(__file__).resolve().parents[1]
probe = subprocess.run(
    [
        "docker",
        "compose",
        "exec",
        "-T",
        "prometheus",
        "promtool",
        "query",
        "instant",
        "http://localhost:9090",
        'up{job="devcollab-api"}',
    ],
    cwd=root,
    check=True,
    capture_output=True,
    text=True,
)
assert "=> 1 " in probe.stdout, "Prometheus API scrape is not healthy"
subprocess.run(
    [
        "docker",
        "compose",
        "exec",
        "-T",
        "prometheus",
        "promtool",
        "check",
        "config",
        "/etc/prometheus/prometheus.yml",
    ],
    cwd=root,
    check=True,
    capture_output=True,
)
password = os.getenv("GRAFANA_PASSWORD") or dotenv_values(root / ".env").get(
    "GRAFANA_PASSWORD"
)
if not password:
    raise RuntimeError(
        "Grafana verification requires the existing local admin credential"
    )
with httpx.Client(
    base_url="http://localhost:3001", auth=("admin", password), timeout=10
) as client:
    health = client.get("/api/health")
    health.raise_for_status()
    assert health.json()["database"] == "ok"
    dashboard = client.get("/api/dashboards/uid/devcollab-api")
    dashboard.raise_for_status()
    data = dashboard.json()["dashboard"]
    assert data["title"] == "DevCollab API"
    assert any(
        panel["title"] == "Durable review jobs by status" for panel in data["panels"]
    )
    datasource = client.get("/api/datasources/uid/devcollab/health")
    if datasource.status_code != 200 or datasource.json().get("status") != "OK":
        print(
            "PASS: Prometheus authenticated scrape, valid configuration and Grafana dashboard provisioning"
        )
        raise RuntimeError(
            "Grafana datasource query is not healthy; inspect its upstream status without changing managed proxy policy"
        )
print(
    "PASS: authenticated API scrape, valid alerts/config, provisioned Grafana dashboard and datasource"
)
