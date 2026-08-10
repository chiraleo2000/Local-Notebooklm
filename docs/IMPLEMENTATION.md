# Implementation Guide

For engineers extending or operating Local NotebookLM.

## Repository layout

```
Local-Notebooklm/
  LICENSE / NOTICE          # MIT + attribution
  app/
    backend/                # FastAPI + Celery + Alembic
    frontend/               # Next.js + Playwright e2e
    docker-compose.yml
    scripts/e2e_smoke.py
  local-stack/              # llama.cpp, embeddings, Speaches, SearXNG, Crawl4AI, Redis
  case-studies/             # SurfSense + Open Notebook (reference only)
  run/                      # Case-study wiring notes
  tools/sonarqube/          # Local SonarQube :3190
  docs/                     # This documentation set
```

## Backend package map (`app/backend/app`)

| Module | Role |
|--------|------|
| `main.py` | FastAPI app, CORS, `/health`, `/api/metrics` |
| `config.py` | Pydantic settings from env |
| `auth.py` | Password, sessions, MFA crypto |
| `models.py` | SQLAlchemy models + pgvector |
| `routers/*` | HTTP endpoints |
| `services/chunking.py` | Token heuristics + chunking |
| `services/retrieve.py` | Hybrid RAG |
| `services/retrieve_rrf.py` | RRF fusion (unit-testable) |
| `services/security.py` | Filename + SSRF validation |
| `services/ingest.py` | Parse/embed/podcast/web pipelines |
| `services/ai_client.py` | HTTP clients for LLM/embed/TTS/crawl |
| `workers/tasks.py` | Celery app + task routes |
| `gpu_lock.py` | Redis single-flight lock |

## Service roles (one image)

Env `SERVICE_ROLE`:
- `migrate` — `alembic upgrade head`
- `api` — uvicorn
- `worker` — celery worker `-Q fast,heavy`
- `beat` — celery beat

## Adding a feature (checklist)
1. Domain change → Alembic migration  
2. Service function (pure where possible)  
3. Router + Pydantic schemas + quotas/auth deps  
4. If heavy: Celery task on `fast` or `heavy`  
5. Unit test without Docker where possible  
6. Playwright or `e2e_smoke.py` for user-visible path  
7. Update TECHNICAL / USER_GUIDE  

## Local bring-up (implementation)

```powershell
# Stack
cd local-stack
copy .env.example .env
# optional: .\scripts\download-models.ps1
docker compose -f docker-compose.yml -f docker-compose.cpu.yml up -d

# App
cd ..\app
copy .env.example .env
docker compose up -d --build
```

## Tests

```powershell
# Backend unit
cd app\backend
.\.venv\Scripts\python.exe -m pytest tests -q

# Live API smoke (stack must be up)
.\.venv\Scripts\python.exe ..\scripts\e2e_smoke.py http://localhost:3101

# Playwright
cd ..\frontend
$env:PLAYWRIGHT_BASE_URL="http://localhost:3100"
npx playwright test
```

## Quality / SonarQube
- Server: `tools/sonarqube` → http://localhost:3190  
- IDE: see [SONARQUBE_IDE.md](./SONARQUBE_IDE.md)  
- Project key: `local-notebooklm`  
- Scanner props: `sonar-project.properties`  

## Configuration knobs
See `app/backend/app/config.py` and compose env:
- Quotas: `MAX_WORKSPACES_PER_USER`, `MAX_FILES_PER_WORKSPACE`, `MAX_FILE_BYTES`
- RAG: `RETRIEVE_*`, `CHUNK_TOKENS`, `EMBED_BATCH_SIZE`
- LLM: `LLM_BASE_URL`, `LLM_MODEL`, `GPU_LOCK_*`

## Inspired patterns (do not copy upstream blindly)
Documented in [NOTICE](../NOTICE) and [ARCHITECTURE.md](./ARCHITECTURE.md).
