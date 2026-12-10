def test_knowledge_concurrency_grounded_answer_and_conversation_privacy(
    client, alice, workspace_id, db
):
    from app.auth import Membership

    h = alice["headers"]
    base = f"/api/v1/workspaces/{workspace_id}/intel"
    document = client.post(
        base + "/knowledge",
        headers=h,
        json={
            "title": "Deployment guide",
            "body": "Restart deployment with a health check.",
            "tags": ["runbook"],
        },
    )
    assert document.status_code == 201
    doc = document.json()
    update = {
        **{key: doc[key] for key in ("title", "body", "tags")},
        "version": doc["version"],
    }
    assert (
        client.put(
            base + "/knowledge/" + doc["id"],
            headers=h,
            json={**update, "body": "Restart deployment safely."},
        ).status_code
        == 200
    )
    assert (
        client.put(base + "/knowledge/" + doc["id"], headers=h, json=update).status_code
        == 409
    )
    answer = client.post(
        base + "/ask", headers=h, json={"question": "Explain deployment restart"}
    )
    assert answer.status_code == 200, answer.text
    thread = answer.json()
    assert thread["messages"][0]["provider"] == "demo"
    assert thread["messages"][0]["sources"][0]["id"] == doc["id"]
    assert "Restart deployment safely." in thread["messages"][0]["answer"]
    other = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Colleague",
            "email": "colleague@example.org",
            "password": "a private colleague password",
        },
    ).json()
    db.add(
        Membership(
            workspace_id=workspace_id, user_id=other["user"]["id"], role="developer"
        )
    )
    db.commit()
    oh = {"Authorization": "Bearer " + other["access_token"]}
    assert (
        client.get(base + "/conversations/" + thread["id"], headers=oh).status_code
        == 404
    )
    assert (
        client.delete(base + "/conversations/" + thread["id"], headers=oh).status_code
        == 404
    )
    assert (
        client.delete(base + "/conversations/" + thread["id"], headers=h).status_code
        == 204
    )
    assert client.get(base + "/conversations", headers=h).json() == []
    assert (
        client.put(
            base + "/knowledge/" + doc["id"],
            headers=h,
            json={**update, "version": doc["version"] + 1, "archived": True},
        ).status_code
        == 200
    )
    assert (
        client.get(base + "/search", headers=h, params={"q": "deployment"}).json()[
            "sources"
        ]
        == []
    )
