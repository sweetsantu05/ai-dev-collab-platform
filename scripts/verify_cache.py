"""Run in the backend container; delete only keys created by this check."""
from uuid import uuid4

from app.cache import connection, get_json, put_json

key = "devcollab:verification:" + str(uuid4())
client = connection()
assert client is not None
try:
    assert get_json(key) is None
    put_json(key, {"synthetic": True})
    assert get_json(key) == {"synthetic": True}
    assert 0 < client.ttl(key) <= 60
    client.delete(key)
    assert get_json(key) is None
    print("PASS: real Redis miss, bounded TTL, roundtrip and deletion")
finally:
    client.delete(key)
