"""Live API feature coverage against a running Local NotebookLM API.

Run: python -m pytest tests/test_api_features.py -q
Requires: API at LIVE_API_URL (default http://localhost:3101)
"""
from __future__ import annotations

import io
import os
import time
import uuid

import httpx
import pyotp
import pytest

BASE = os.environ.get("LIVE_API_URL", "http://localhost:3101")


def _api_up() -> bool:
    try:
        r = httpx.get(f"{BASE}/health", timeout=3.0)
        return r.status_code == 200
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _api_up(), reason="Live API not reachable")


@pytest.fixture
def client():
    with httpx.Client(base_url=BASE, timeout=60.0, follow_redirects=True) as c:
        yield c


@pytest.fixture
def authed(client: httpx.Client):
    email = f"feat_{uuid.uuid4().hex[:10]}@example.com"
    username = f"u{uuid.uuid4().hex[:8]}"
    password = "Password1"
    r = client.post("/api/auth/register", json={"email": email, "username": username, "password": password})
    assert r.status_code == 200, r.text
    r = client.post("/api/auth/login", json={"login": email, "password": password})
    assert r.status_code == 200, r.text
    r = client.post("/api/auth/mfa/start")
    assert r.status_code == 200, r.text
    secret = r.json()["secret"]
    code = pyotp.TOTP(secret).now()
    r = client.post("/api/auth/mfa/verify", json={"code": code, "secret": secret})
    assert r.status_code == 200, r.text
    assert r.json()["mfa_enabled"] is True
    return {"email": email, "username": username, "password": password}


class TestHealthMetrics:
    def test_health(self, client: httpx.Client):
        r = client.get("/health")
        assert r.json()["status"] == "ok"

    def test_metrics(self, client: httpx.Client):
        r = client.get("/api/metrics")
        assert r.status_code == 200
        body = r.json()
        assert body["max_workspaces_per_user"] == 5
        assert body["max_files_per_workspace"] == 10
        assert body["max_file_bytes"] == 100 * 1024 * 1024


class TestAuthGates:
    def test_me_requires_auth(self, client: httpx.Client):
        assert client.get("/api/auth/me").status_code == 401

    def test_workspace_requires_mfa(self, client: httpx.Client):
        email = f"nomfa_{uuid.uuid4().hex[:8]}@example.com"
        user = f"n{uuid.uuid4().hex[:8]}"
        assert client.post("/api/auth/register", json={"email": email, "username": user, "password": "Password1"}).status_code == 200
        assert client.post("/api/auth/login", json={"login": email, "password": "Password1"}).status_code == 200
        r = client.post("/api/workspaces", json={"name": "blocked"})
        assert r.status_code == 403


class TestWorkspacesQuotas:
    def test_create_list_delete_and_cap(self, client: httpx.Client, authed):
        ids = []
        for i in range(5):
            r = client.post("/api/workspaces", json={"name": f"ws-{i}", "description": "d"})
            assert r.status_code == 200, r.text
            ids.append(r.json()["id"])
        r = client.post("/api/workspaces", json={"name": "overflow"})
        assert r.status_code == 400
        r = client.get("/api/workspaces")
        assert r.status_code == 200
        assert len(r.json()) == 5
        r = client.delete(f"/api/workspaces/{ids[0]}")
        assert r.status_code == 200
        r = client.post("/api/workspaces", json={"name": "after-delete"})
        assert r.status_code == 200


class TestSourcesJobsChat:
    def test_upload_list_jobs_chat_and_file_cap(self, client: httpx.Client, authed):
        wid = client.post("/api/workspaces", json={"name": "docs"}).json()["id"]
        # upload one text file
        files = {"file": ("note.txt", io.BytesIO(b"Local NotebookLM test document about hybrid RAG.\n" * 20), "text/plain")}
        r = client.post(f"/api/workspaces/{wid}/sources", files=files)
        assert r.status_code == 200, r.text
        source = r.json()
        assert source["filename"] == "note.txt"

        # jobs list
        r = client.get(f"/api/workspaces/{wid}/jobs")
        assert r.status_code == 200
        assert len(r.json()) >= 1
        job_id = r.json()[0]["id"]
        r = client.get(f"/api/jobs/{job_id}")
        assert r.status_code == 200

        # wait briefly for worker (may stay queued if embeddings down — still OK for API)
        for _ in range(15):
            srcs = client.get(f"/api/workspaces/{wid}/sources").json()
            if srcs and srcs[0]["status"] in {"ready", "failed", "embedding", "parsing"}:
                break
            time.sleep(1)

        # chat session create + message endpoint exists
        chat = client.post(f"/api/workspaces/{wid}/chats", json={"title": "t1"}).json()
        assert chat["id"]
        chats = client.get(f"/api/workspaces/{wid}/chats").json()
        assert any(c["id"] == chat["id"] for c in chats)

        # fill remaining files to 10 then reject 11th
        count = client.get(f"/api/workspaces/{wid}/sources").json()
        for i in range(10 - len(count)):
            f = {"file": (f"f{i}.txt", io.BytesIO(b"x" * 20), "text/plain")}
            assert client.post(f"/api/workspaces/{wid}/sources", files=f).status_code == 200
        f = {"file": ("overflow.txt", io.BytesIO(b"nope"), "text/plain")}
        assert client.post(f"/api/workspaces/{wid}/sources", files=f).status_code == 400

    def test_reject_ssrf_web_source(self, client: httpx.Client, authed):
        wid = client.post("/api/workspaces", json={"name": "web"}).json()["id"]
        r = client.post(f"/api/workspaces/{wid}/sources/web", json={"url": "http://127.0.0.1/secret"})
        assert r.status_code == 400

    def test_podcast_job_enqueued(self, client: httpx.Client, authed):
        wid = client.post("/api/workspaces", json={"name": "pod"}).json()["id"]
        r = client.post(f"/api/workspaces/{wid}/podcast")
        assert r.status_code == 200
        assert r.json()["job_type"] == "podcast"


class TestLogout:
    def test_logout(self, client: httpx.Client, authed):
        assert client.post("/api/auth/logout").status_code == 200
        assert client.get("/api/auth/me").status_code == 401
