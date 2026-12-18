"""Use only on an isolated development PostgreSQL/RabbitMQ stack."""

import os
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

if os.environ.get("APP_ENV") not in {"development", "test"}:
    raise SystemExit("Use an explicitly configured development or test stack")
name = "index_smoke_" + uuid4().hex[:12]
original = make_url(os.environ["DATABASE_URL"])
admin = create_engine(original.set(database="postgres"), isolation_level="AUTOCOMMIT")
with admin.connect() as conn:
    conn.execute(text(f"CREATE DATABASE {name}"))
os.environ["DATABASE_URL"] = original.set(database=name).render_as_string(
    hide_password=False
)
os.environ["PYTHONPATH"] = os.getcwd()
os.environ["INDEX_SMOKE_QUEUE"] = name
os.environ["INTEL_JOB_MODE"] = "celery"
worker = None
marker_dir = TemporaryDirectory(prefix="index-recovery-")
signal = Path(marker_dir.name) / "worker-claimed"
os.environ["INDEX_SMOKE_SIGNAL"] = str(signal)
try:
    subprocess.run(["alembic", "upgrade", "head"], check=True)
    from app.db import SessionLocal, engine
    from app.main import app
    from app.repository_jobs import IndexJob, celery_app, reconcile
    from fastapi.testclient import TestClient

    celery_app.conf.task_default_queue = name

    def launch(block):
        setup = """
import os, time
from pathlib import Path
from app import repository_jobs as j
j.celery_app.conf.task_default_queue = os.environ["INDEX_SMOKE_QUEUE"]
if os.environ.get("INDEX_SMOKE_BLOCK") == "1":
    def wait_after_claim(*args, **kwargs):
        Path(os.environ["INDEX_SMOKE_SIGNAL"]).touch()
        time.sleep(120)
    j.source_snapshot = wait_after_claim
j.celery_app.worker_main(["worker", "--pool=solo", "-Q", os.environ["INDEX_SMOKE_QUEUE"], "--loglevel=ERROR", "--without-gossip", "--without-mingle", "--without-heartbeat"])
"""
        return subprocess.Popen(
            [sys.executable, "-c", setup],
            env={**os.environ, "INDEX_SMOKE_BLOCK": str(int(block))},
        )

    with TestClient(app) as client:
        signup = client.post(
            "/api/v1/auth/register",
            json={
                "name": "Index fixture",
                "email": name + "@example.org",
                "password": str(uuid4()),
            },
        )
        assert signup.status_code == 201, signup.status_code
        headers = {"Authorization": "Bearer " + signup.json()["access_token"]}
        ws = client.post(
            "/api/v1/workspaces",
            json={"name": "Isolated indexing fixture"},
            headers=headers,
        )
        assert ws.status_code == 201, ws.status_code
        root = "/api/v1/workspaces/" + ws.json()["id"] + "/github"
        connected = client.post(
            root, json={"mode": "fixture", "slug": "example/compass"}, headers=headers
        )
        assert connected.status_code == 201, connected.status_code
        repo = root + "/" + connected.json()["id"]
        old = client.post(repo + "/index", json={"branch": "main"}, headers=headers)
        assert old.status_code == 200 and old.json()["indexed_branch"] == "main"
        worker = launch(True)
        body = {"branch": "docs", "request_key": str(uuid4())}
        queued = client.post(repo + "/index-jobs", json=body, headers=headers)
        assert queued.status_code == 202 and queued.json()["status"] == "queued"
        job_id = queued.json()["id"]
        replay = client.post(repo + "/index-jobs", json=body, headers=headers)
        assert replay.status_code == 202 and replay.json()["id"] == job_id
        conflict = client.post(
            repo + "/index-jobs",
            json={**body, "request_key": str(uuid4())},
            headers=headers,
        )
        assert conflict.status_code == 409
        for _ in range(60):
            if signal.exists():
                break
            time.sleep(0.25)
        assert signal.exists(), "The dedicated Celery worker never claimed the fixture"
        worker.kill()
        worker.wait(timeout=10)
        assert client.get(repo, headers=headers).json()["indexed_branch"] == "main"
        with SessionLocal.begin() as db:
            row = db.get(IndexJob, job_id)
            assert row.status == "running" and row.attempt == 1
            row.lease_until = 0
        worker = launch(False)
        reconcile.run()
        for _ in range(80):
            state = client.get(repo + "/index-jobs/latest", headers=headers).json()
            if state["status"] in {"succeeded", "failed", "cancelled"}:
                break
            time.sleep(0.25)
        assert state["status"] == "succeeded" and state["attempt"] == 2, state
        assert state["files_processed"] == state["files_total"] == 2
        assert client.get(repo, headers=headers).json()["indexed_branch"] == "docs"
        print(
            "PASS: isolated PostgreSQL, RabbitMQ, Celery, idempotency, old snapshot preservation, hard worker termination and lease recovery."
        )
finally:
    if worker and worker.poll() is None:
        worker.terminate()
        try:
            worker.wait(timeout=5)
        except subprocess.TimeoutExpired:
            worker.kill()
            worker.wait(timeout=5)
    try:
        if "celery_app" in globals():
            with celery_app.connection_for_write() as broker:
                channel = broker.channel()
                try:
                    channel.queue_delete(queue=name)
                finally:
                    channel.close()
    finally:
        if "engine" in globals():
            engine.dispose()
        with admin.connect() as conn:
            conn.execute(text(f"DROP DATABASE {name} WITH (FORCE)"))
        admin.dispose()
        marker_dir.cleanup()
