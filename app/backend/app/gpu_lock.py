from __future__ import annotations

import time
from contextlib import contextmanager
from typing import Iterator
from uuid import uuid4

import redis

from app.config import settings


def redis_client() -> redis.Redis:
    return redis.from_url(settings.redis_url, decode_responses=True)


@contextmanager
def gpu_lock(timeout: float = 120.0, poll: float = 0.25) -> Iterator[str]:
    """Single-flight lock so only one llama.cpp generation uses the GPU."""
    r = redis_client()
    token = str(uuid4())
    key = settings.gpu_lock_key
    deadline = time.time() + timeout
    acquired = False
    while time.time() < deadline:
        if r.set(key, token, nx=True, ex=settings.gpu_lock_ttl_seconds):
            acquired = True
            break
        time.sleep(poll)
    if not acquired:
        raise TimeoutError("Timed out waiting for GPU lock")
    try:
        yield token
    finally:
        # release only if we still own the lock
        lua = """
        if redis.call('get', KEYS[1]) == ARGV[1] then
            return redis.call('del', KEYS[1])
        else
            return 0
        end
        """
        r.eval(lua, 1, key, token)
