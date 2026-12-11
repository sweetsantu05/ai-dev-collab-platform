"""Kill only a dedicated synthetic worker; observe actual beat/broker recovery.

Run inside the isolated test backend with the normal worker and scheduler running.
No submitted source is executed. Only Demo.review in the child fixture is delayed.
"""

import os
import subprocess
import sys
import time
from datetime import timedelta
from uuid import uuid4

import httpx
from app.ai_provider import provider
from app.db import SessionLocal
from app.intel import celery_app, process_review
from app.intel_models import Review, now

assert os.getenv("APP_ENV") == "test", "Requires isolated APP_ENV=test stack"
assert provider().name == "demo", "Paid provider calls are forbidden in this smoke"
queue = "devcollab-kill-fixture-" + uuid4().hex
worker = None
try:
    with httpx.Client(base_url="http://localhost:8000/api/v1", timeout=20) as client:
        account = client.post(
            "/auth/register",
            json={
                "name": "Killed worker fixture",
                "email": f"killed-worker-{uuid4()}@example.org",
                "password": str(uuid4()),
            },
        )
        account.raise_for_status()
        user = account.json()
        workspace = client.post(
            "/workspaces",
            headers={"Authorization": "Bearer " + user["access_token"]},
            json={"name": "Actual worker termination"},
        )
        workspace.raise_for_status()
        with SessionLocal.begin() as db:
            assert db.get_bind().dialect.name == "postgresql"
            review = Review(
                workspace_id=workspace.json()["id"],
                user_id=user["user"]["id"],
                submission_key=str(uuid4()),
                language="python",
                code="try:\n    run()\nexcept:\n    pass",
                context="",
                provider="demo",
                status="queued",
            )
            db.add(review)
            db.flush()
            identifier = review.id
    child = """
import sys,time
from app.ai_provider import Demo
original=Demo.review
def delayed(self,*args):
    time.sleep(90)
    return original(self,*args)
Demo.review=delayed
from app.intel import celery_app
celery_app.worker_main(['worker','--pool=solo','--concurrency=1','--queues='+sys.argv[1],
    '--hostname='+sys.argv[1]+'@%h','--without-gossip','--without-mingle','--without-heartbeat','--loglevel=ERROR'])
"""
    worker = subprocess.Popen(
        [sys.executable, "-c", child, queue],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    process_review.apply_async(args=[identifier], queue=queue, retry=False)
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        with SessionLocal() as db:
            status = db.get(Review, identifier).status
        if status == "running":
            break
        if worker.poll() is not None:
            raise RuntimeError("Fixture worker exited before claim")
        time.sleep(0.2)
    assert status == "running", "Dedicated worker failed to claim its task"
    worker.kill()
    worker.wait(timeout=10)
    assert worker.returncode < 0, "Expected actual operating-system signal termination"
    with SessionLocal.begin() as db:
        row = db.get(Review, identifier)
        assert row.status == "running"
        version = row.version
        # Advance only this fixture's stale timestamp, avoiding a three-minute wait.
        row.updated_at = now() - timedelta(minutes=4)
    print(
        "Observed real dedicated worker termination with durable running state",
        flush=True,
    )
    deadline = time.monotonic() + 95
    while time.monotonic() < deadline:
        with SessionLocal() as db:
            row = db.get(Review, identifier)
            if row.status == "completed":
                assert row.recovery_count == 1 and row.version > version
                assert row.findings[0]["line"] == 3
                break
            assert row.status != "failed", "Recovered review failed"
        time.sleep(1)
    else:
        raise AssertionError(
            "Scheduler did not recover the killed attempt within95 seconds"
        )
    print(
        "PASS: actual SIGKILL, durable state, scheduled RabbitMQ redispatch and successful fenced completion"
    )
finally:
    if worker is not None and worker.poll() is None:
        worker.kill()
        worker.wait(timeout=10)
    with celery_app.connection_for_write() as connection:
        connection.default_channel.queue_delete(queue=queue)
