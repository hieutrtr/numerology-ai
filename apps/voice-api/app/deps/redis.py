"""Redis dependency helpers for caching session context and voice assets."""
from __future__ import annotations

import os
from collections.abc import AsyncGenerator

from redis.asyncio import Redis

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
MAX_CONNECTIONS = int(os.getenv("REDIS_MAX_CONNECTIONS", "20"))

_client: Redis | None = None


def get_redis_client() -> Redis:
    global _client
    if _client is None:
        _client = Redis.from_url(REDIS_URL, encoding="utf-8", decode_responses=False, max_connections=MAX_CONNECTIONS)
    return _client


async def get_redis() -> AsyncGenerator[Redis, None]:
    client = get_redis_client()
    try:
        yield client
    finally:
        # keep connection pooled for reuse; do not close here
        pass
