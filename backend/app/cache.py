"""Optional cache-aside reads. Authorization and generation lookup stay in SQL."""

import hashlib
import json
import os
from functools import lru_cache

import redis

MAX_BYTES = 100_000
TTL_SECONDS = 60


@lru_cache
def connection():
    url = os.getenv("REDIS_URL")
    return (
        redis.Redis.from_url(url, socket_timeout=0.15, socket_connect_timeout=0.15)
        if url
        else None
    )


def dashboard_key(workspace_id: str, user_id: str, revision: int, filters: dict) -> str:
    suffix = hashlib.sha256(json.dumps(filters, sort_keys=True).encode()).hexdigest()
    return f"devcollab:dashboard:{workspace_id}:{user_id}:{revision}:{suffix}"


def get_json(key: str) -> dict | None:
    client = connection()
    if client is None:
        return None
    try:
        value = client.get(key)
        if value is None or len(value) > MAX_BYTES:
            return None
        decoded = json.loads(value)
        return decoded if isinstance(decoded, dict) else None
    except (redis.RedisError, ValueError, TypeError):
        # Cache loss must not block a read. Authentication/rate limits do not use this fallback.
        return None


def put_json(key: str, value: dict) -> None:
    client = connection()
    if client is None:
        return
    encoded = json.dumps(value, separators=(",", ":")).encode()
    if len(encoded) > MAX_BYTES:
        return
    try:
        client.set(key, encoded, ex=TTL_SECONDS)
    except redis.RedisError:
        return
