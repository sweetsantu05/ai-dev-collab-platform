"""Real PostgreSQL confirmation race. All records are synthetic and isolated by workspace."""
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import httpx

ROOT="http://localhost:8000/api/v1"
with httpx.Client(base_url=ROOT,timeout=20) as client:
    registered=client.post("/auth/register",json={"name":"Tool transaction fixture","email":f"tool-race-{uuid4()}@example.org","password":str(uuid4())})
    registered.raise_for_status()
    headers={"Authorization":"Bearer "+registered.json()["access_token"]}
    client.headers.update(headers)
    workspace=client.post("/workspaces",json={"name":"Tool race check"})
    workspace.raise_for_status()
    root=f"/workspaces/{workspace.json()['id']}"
    project=client.post(root+"/projects",json={"name":"Race project","key":"TOOL"})
    project.raise_for_status()
    pid=project.json()["id"]
    preview=client.post(root+"/intel/tools/invoke",json={"name":"draft_issue","project_id":pid,"issue":{"title":"Create once"}})
    preview.raise_for_status()
    assert client.get(root+"/projects/"+pid+"/issues").json()==[]
    path=root+"/intel/tools/previews/"+preview.json()["preview_id"]+"/confirm"
    def confirm(_):
        result=httpx.post(ROOT+path,headers=headers,json={"confirmed":True},timeout=20)
        result.raise_for_status()
        return result.json()["id"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(confirm,range(2)))
    assert results[0]==results[1]
    assert len(client.get(root+"/projects/"+pid+"/issues").json())==1
    events=client.get(root+"/activity").json()
    assert sum(item["kind"]=="tool.confirmed" for item in events)==1
    print("PASS: PostgreSQL preview isolation, concurrent confirmation idempotency and atomic audit")
