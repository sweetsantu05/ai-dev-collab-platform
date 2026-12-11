"""Seed one abandoned synthetic attempt; observe scheduled recovery via real broker."""
import time
from datetime import timedelta
from uuid import uuid4

import httpx

from app import auth  # noqa: F401 -- register referenced identity models
from app.db import SessionLocal
from app.intel_models import Review, now

with httpx.Client(base_url="http://localhost:8000/api/v1",timeout=10) as client:
    account=client.post("/auth/register",json={"name":"Recovery fixture","email":f"recovery-{uuid4()}@example.org","password":str(uuid4())})
    account.raise_for_status()
    user=account.json()
    client.headers["Authorization"]="Bearer "+user["access_token"]
    workspace=client.post("/workspaces",json={"name":"Synthetic interrupted job"})
    workspace.raise_for_status()
    wid=workspace.json()["id"]
    with SessionLocal.begin() as db:
        row=Review(workspace_id=wid,user_id=user["user"]["id"],submission_key=str(uuid4()),
                   language="python",code="try:\n    run()\nexcept:\n    pass",context="",
                   provider="demo",status="running",updated_at=now()-timedelta(minutes=4))
        db.add(row)
        db.flush()
        identifier=row.id
    # Beat ticks every minute. Polling this check does not invoke reconciliation.
    for attempt in range(90):
        response=client.get(f"/workspaces/{wid}/intel/reviews/{identifier}")
        response.raise_for_status()
        result=response.json()
        if result["status"]=="completed":
            break
        if result["status"]=="failed":
            raise AssertionError("Scheduled recovery failed")
        time.sleep(1)
    assert result["status"]=="completed",result["status"]
    assert result["findings"][0]["line"]==3
    with SessionLocal() as db:
        assert db.get(Review,identifier).recovery_count==1
    print("PASS: scheduler discovered an abandoned attempt; broker/worker completed recovery")
