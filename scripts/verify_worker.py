"""Run inside the API container against its isolated demonstration stack."""
import time
from uuid import uuid4

import httpx

with httpx.Client(base_url="http://localhost:8000/api/v1", timeout=10) as client:
    registered = client.post("/auth/register",json={"name":"Synthetic worker check","email":f"worker-{uuid4()}@example.org","password":str(uuid4())})
    registered.raise_for_status()
    client.headers["Authorization"]="Bearer "+registered.json()["access_token"]
    workspace=client.post("/workspaces",json={"name":"Synthetic worker verification"})
    workspace.raise_for_status()
    path=f"/workspaces/{workspace.json()['id']}/intel/reviews"
    submitted=client.post(path,json={"language":"python","code":"try:\n    run()\nexcept:\n    pass","submission_key":str(uuid4())})
    submitted.raise_for_status()
    identifier=submitted.json()["id"]
    for attempt in range(30):
        response=client.get(path+"/"+identifier)
        response.raise_for_status()
        result=response.json()
        if result["status"] in {"completed","failed","cancelled"}:
            break
        time.sleep(1)
    assert result["status"]=="completed",result["status"]
    assert result["provider"]=="demo"
    assert result["findings"][0]["line"]==3
    print("PASS: PostgreSQL API persistence, RabbitMQ delivery, Celery review and finding persistence")
