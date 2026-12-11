import redis

from app import cache


class FakeCache:
    def __init__(self):
        self.items = {}
        self.ttl = None

    def get(self, key):
        return self.items.get(key)

    def set(self, key, value, ex):
        self.items[key] = value
        self.ttl = ex


def test_generation_scope_and_write_invalidation(
    client, alice, workspace_id, monkeypatch
):
    storage = FakeCache()
    monkeypatch.setattr(cache, "connection", lambda: storage)
    h = alice["headers"]
    path = f"/api/v1/workspaces/{workspace_id}"
    initial = client.get(path + "/dashboard", headers=h)
    assert initial.status_code == 200
    assert storage.ttl == 60
    assert client.get(path + "/dashboard", headers=h).json() == initial.json()
    project = client.post(
        path + "/projects", headers=h, json={"name": "Cached", "key": "CACHE"}
    ).json()
    response = client.get(path + "/dashboard", headers=h)
    assert response.json()["active_projects"] == 1
    client.post(
        path + "/projects/" + project["id"] + "/issues",
        headers=h,
        json={"title": "Invalidate"},
    )
    assert client.get(path + "/dashboard", headers=h).json()["open_issues"] == 1
    assert len(storage.items) == 3
    a = cache.dashboard_key(workspace_id, "user-a", 1, {})
    assert a != cache.dashboard_key(workspace_id, "user-b", 1, {})
    assert a != cache.dashboard_key("other", "user-a", 1, {})


def test_corrupt_or_unavailable_cache_is_a_miss(monkeypatch):
    storage = FakeCache()
    monkeypatch.setattr(cache, "connection", lambda: storage)
    storage.items["bad"] = b"not-json"
    assert cache.get_json("bad") is None

    def outage(*args, **kwargs):
        raise redis.ConnectionError("offline")

    monkeypatch.setattr(storage, "get", outage)
    monkeypatch.setattr(storage, "set", outage)
    assert cache.get_json("anything") is None
    cache.put_json("anything", {"safe": "fallback"})
