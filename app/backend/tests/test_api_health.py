"""Live API health and auth validation (no heavy local imports).

Requires API at LIVE_API_URL (default http://localhost:3101).
"""
from __future__ import annotations

import os
import uuid

import httpx
import pytest

BASE = os.environ.get("LIVE_API_URL", "http://localhost:3101")


def _api_up() -> bool:
    try:
        return httpx.get(f"{BASE}/health", timeout=3.0).status_code == 200
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _api_up(), reason="Live API not reachable")


@pytest.fixture
def client():
    with httpx.Client(base_url=BASE, timeout=30.0, follow_redirects=True) as c:
        yield c


def test_health(client: httpx.Client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert "service_role" in body


def test_metrics_shape(client: httpx.Client):
    r = client.get("/api/metrics")
    assert r.status_code == 200
    body = r.json()
    assert body["max_workspaces_per_user"] == 5
    assert body["max_files_per_workspace"] == 10
    assert body["max_file_bytes"] == 100 * 1024 * 1024
    assert "gpu_lock_held" in body


def test_me_unauthorized(client: httpx.Client):
    assert client.get("/api/auth/me").status_code == 401


def test_register_validation_weak_password(client: httpx.Client):
    email = f"weak_{uuid.uuid4().hex[:8]}@example.com"
    r = client.post(
        "/api/auth/register",
        json={"email": email, "username": f"u{uuid.uuid4().hex[:8]}", "password": "weak"},
    )
    assert r.status_code == 422


def test_register_validation_missing_uppercase(client: httpx.Client):
    email = f"nou_{uuid.uuid4().hex[:8]}@example.com"
    r = client.post(
        "/api/auth/register",
        json={"email": email, "username": f"u{uuid.uuid4().hex[:8]}", "password": "password1"},
    )
    assert r.status_code == 422
    assert "uppercase" in r.text.lower()


def test_register_invalid_username(client: httpx.Client):
    r = client.post(
        "/api/auth/register",
        json={"email": f"b_{uuid.uuid4().hex[:8]}@example.com", "username": "bad user!", "password": "Password1"},
    )
    assert r.status_code == 422
