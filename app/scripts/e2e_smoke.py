#!/usr/bin/env python3
"""E2E smoke checks against running API (http://localhost:3101).

Requires: API up on http://localhost:3101, redis, db. MFA uses pyotp with enrolled secret.
LLM/embeddings optional for chat assertion (skipped if unreachable).
"""
from __future__ import annotations

import io
import sys
import time

import httpx
import pyotp

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:3101"
WORKSPACES_PATH = "/api/workspaces"
client = httpx.Client(base_url=BASE, timeout=60.0, follow_redirects=True)


def main() -> None:
    email = f"user{int(time.time())}@example.com"
    username = f"user{int(time.time())}"
    password = "Password1"

    r = client.post("/api/auth/register", json={"email": email, "username": username, "password": password})
    assert r.status_code == 200, r.text
    r = client.post("/api/auth/login", json={"login": email, "password": password})
    assert r.status_code == 200, r.text

    # MFA required before workspaces
    r = client.post(WORKSPACES_PATH, json={"name": "should-fail"})
    assert r.status_code == 403, r.text

    r = client.post("/api/auth/mfa/start")
    assert r.status_code == 200, r.text
    secret = r.json()["secret"]
    code = pyotp.TOTP(secret).now()
    r = client.post("/api/auth/mfa/verify", json={"code": code, "secret": secret})
    assert r.status_code == 200, r.text

    ids = []
    for i in range(5):
        r = client.post(WORKSPACES_PATH, json={"name": f"ws-{i}"})
        assert r.status_code == 200, r.text
        ids.append(r.json()["id"])
    r = client.post(WORKSPACES_PATH, json={"name": "ws-overflow"})
    assert r.status_code == 400, r.text

    wid = ids[0]
    for i in range(10):
        content = f"hello document {i}\n" * 20
        files = {"file": (f"doc{i}.txt", io.BytesIO(content.encode()), "text/plain")}
        r = client.post(f"/api/workspaces/{wid}/sources", files=files)
        assert r.status_code == 200, r.text
    files = {"file": ("doc11.txt", io.BytesIO(b"nope"), "text/plain")}
    r = client.post(f"/api/workspaces/{wid}/sources", files=files)
    assert r.status_code == 400, r.text

    # oversized
    big = b"x" * (100 * 1024 * 1024 + 1)
    # Use fresh workspace with free slots — delete not implemented; use ws 1 after deleting conceptually
    # Instead hit size check on workspace that still has room — fill ws1 with fewer files
    wid2 = ids[1]
    files = {"file": ("big.bin", io.BytesIO(big), "application/octet-stream")}
    r = client.post(f"/api/workspaces/{wid2}/sources", files=files)
    assert r.status_code == 400, r.text

    r = client.get("/api/metrics")
    assert r.status_code == 200, r.text
    print("E2E OK:", email)


if __name__ == "__main__":
    main()
