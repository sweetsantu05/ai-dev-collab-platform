"""Synthetic API races against PostgreSQL. Run inside a started API container."""
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import httpx

ROOT = "http://localhost:8000/api/v1"


def request(method, path, token=None, **kwargs):
    headers = {"Authorization": "Bearer " + token} if token else {}
    return httpx.request(method, ROOT + path, headers=headers, timeout=30, **kwargs)


def checked(response, status):
    assert response.status_code == status, (response.status_code, response.text)
    return response.json() if response.content else None


account = checked(request("POST", "/auth/register", json={
    "name": "Synthetic transaction check", "email": f"race-{uuid4()}@example.org",
    "password": str(uuid4()),
}), 201)
token = account["access_token"]
workspace = checked(request("POST", "/workspaces", token, json={"name": "Transaction checks"}), 201)
base = f"/workspaces/{workspace['id']}"
project = checked(request("POST", base+"/projects", token, json={"name": "Races", "key": "RACE"}), 201)
path = base+"/projects/"+project["id"]


def create(index):
    return checked(request("POST", path+"/issues", token, json={"title": f"Concurrent {index}"}), 201)


with ThreadPoolExecutor(max_workers=6) as pool:
    issues = list(pool.map(create, range(12)))
assert len({item["identifier"] for item in issues}) == 12

issue = issues[0]
route = path+"/issues/"+issue["id"]


def edit(title):
    return request("PATCH", route, token, json={"version": issue["version"], "title": title})


# One version may be consumed once. A losing write must not append activity.
before = checked(request("GET", path+"/activity", token), 200)
with ThreadPoolExecutor(max_workers=2) as pool:
    edits = list(pool.map(edit, ["First writer", "Second writer"]))
assert sorted(response.status_code for response in edits) == [200, 409]
after = checked(request("GET", path+"/activity", token), 200)
assert len(after) == len(before)+1
persisted = checked(request("GET", route, token), 200)
assert persisted["version"] == issue["version"]+1

# Link validation must roll back the entire write, preserving title and version.
checked(request("PATCH", route, token, json={
    "version": persisted["version"], "title": "Must roll back", "assignee_id": str(uuid4()),
}), 422)
assert checked(request("GET", route, token), 200) == persisted
outsider = checked(request("POST", "/auth/register", json={
    "name": "Other tenant", "email": f"outsider-{uuid4()}@example.org", "password": str(uuid4()),
}), 201)["access_token"]
assert request("GET", route, outsider).status_code in {403, 404}
assert request("PATCH", route, outsider, json={"version": persisted["version"], "title": "Forbidden"}).status_code in {403, 404}
assert checked(request("GET", route, token), 200) == persisted
print("PASS: 12 concurrent identifiers, stale-edit conflict, atomic activity, rollback and tenant isolation")

# Project lock plus the moved issue version serializes concurrent board intent.
current = checked(request("GET", route, token), 200)
def move_same_version(index):
    return request("POST", route+"/move", token, json={
        "version": current["version"], "status": "todo" if index else "backlog"
    }).status_code
with ThreadPoolExecutor(max_workers=2) as pool:
    statuses = sorted(pool.map(move_same_version, range(2)))
assert statuses == [200, 409], statuses
print("PASS: PostgreSQL relative board movement rejects concurrent stale intent")

# A losing knowledge edit must not create a revision, even under real SQL concurrency.
docs=base+"/intel/knowledge"
document=checked(request("POST",docs,token,json={
    "title":"Transaction runbook","body":"Initial procedure","project_id":project["id"]}),201)
def edit_document(index):
    return request("PUT",docs+"/"+document["id"],token,json={
        "version":1,"title":"Transaction runbook","body":f"Procedure {index}",
        "project_id":project["id"]}).status_code
with ThreadPoolExecutor(max_workers=2) as pool:
    statuses=sorted(pool.map(edit_document,range(2)))
assert statuses==[200,409],statuses
history=checked(request("GET",docs+"/"+document["id"]+"/history",token),200)
assert [row["version"] for row in history]==[2,1]
print("PASS: PostgreSQL knowledge update and immutable revision publish atomically under concurrent edits")
