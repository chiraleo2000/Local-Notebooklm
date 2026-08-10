# Local NotebookLM

Self-hosted **NotebookLM-style** research assistant that runs entirely on your machine (or LAN) with **zero vendor API keys** on the default path.

Upload documents into personal workspaces, retrieve with hybrid RAG, chat with citations, and generate podcast-style overviews — without sending your data to OpenAI, Anthropic, Gemini, or similar clouds.

**License:** [MIT](LICENSE) · **Attribution:** [NOTICE](NOTICE) (inspired by SurfSense & Open Notebook; not a fork or merge)

---

## Why this project exists

Google NotebookLM is excellent, but it is cloud-hosted. Local NotebookLM aims for the same *product shape* (notebooks → sources → grounded chat / audio) while keeping:

- Data and models under your control
- No required SaaS LLM keys
- Hard multi-user quotas and MFA
- An Open WebUI–like chat shell for day-to-day use

Architecture patterns were **studied** from [SurfSense](https://github.com/MODSetter/SurfSense) (Celery dual queues, Docling ETL, hybrid RRF) and [Open Notebook](https://github.com/lfnovo/open-notebook) (notebook → sources → chat/podcast flow). Their codebases are **not merged** into `app/`. Optional clones live under `case-studies/` for reference only (see [docs/CASE_STUDIES.md](docs/CASE_STUDIES.md)).

---

## Features

| Area | What you get |
|------|----------------|
| Auth | Register / login, HTTP-only sessions, **TOTP MFA** (required before workspaces) |
| Workspaces | Up to **5** per user |
| Sources | Upload files (PDF/text and more), optional public URL ingest |
| Quotas | **10 files / workspace**, **100 MB / file** |
| RAG | Chunk → embed → **pgvector + FTS + RRF** fusion → cited SSE chat |
| Jobs | Celery `fast` / `heavy` queues with progress in the UI |
| Podcast | Overview audio job via Speaches (when models are available) |
| Local AI | llama.cpp LLM (GPU preferred) + CPU embeddings + Speaches + SearXNG + Crawl4AI |

---

## Architecture (short)

```
Browser (Next.js :3100)
    │
FastAPI (:3101) ── Postgres/pgvector (:3102)
    │
Celery + Redis (:3103) ── parse / embed / podcast / web
    │
local-stack: LLM (:3104) · embeddings (:3105) · Speaches (:3106)
             SearXNG (:3107) · Crawl4AI (:3108)
```

Deep dive: [docs/TECHNICAL.md](docs/TECHNICAL.md) · [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

---

## Resource requirements

| Profile | RAM | Disk | GPU |
|---------|-----|------|-----|
| Minimum (CPU infra) | **16 GB** | **25 GB** | None |
| Recommended | **32 GB** | **40–60 GB** | Optional NVIDIA |
| Local chat (7B Q4) | **32 GB** | **50–80 GB** | **8 GB VRAM** |

Details: [docs/SETUP.md](docs/SETUP.md) · [docs/HARDWARE.md](docs/HARDWARE.md)

---

## Quick start (Docker Compose)

```powershell
git clone https://github.com/chiraleo2000/Local-Notebooklm.git
cd Local-Notebooklm

# 1) Shared AI services (CPU-friendly override)
cd local-stack
copy .env.example .env
docker compose -f docker-compose.yml -f docker-compose.cpu.yml up -d

# 2) Product app
cd ..\app
copy .env.example .env
docker compose up -d --build
```

Open **http://localhost:3100** → Register → MFA → workspace → upload → chat.

Full install: [docs/SETUP.md](docs/SETUP.md) · Ports **3100–3199**: [docs/PORTS.md](docs/PORTS.md)

### UI preview

| Login | App |
|-------|-----|
| ![Login](docs/images/01-login.png) | ![App](docs/images/05-app-workspace.png) |

Step-by-step screenshots: [docs/USER_GUIDE.md](docs/USER_GUIDE.md)

---

## Repository layout

```
Local-Notebooklm/
  LICENSE / NOTICE          MIT + inspiration attribution
  README.md                 This file
  app/                      Product (FastAPI + Celery + Next.js)
  local-stack/              Shared local AI infra
  run/                      Case-study wiring notes
  tools/sonarqube/          Local SonarQube (:3190)
  docs/                     User, technical, setup, quality docs
  case-studies/             Optional local clones (gitignored; clone yourself)
```

---

## Documentation

| Doc | Audience |
|-----|----------|
| [USER_GUIDE.md](docs/USER_GUIDE.md) | End users — **screenshots**, MFA, chat, quotas |
| [SETUP.md](docs/SETUP.md) | Install, **resources**, Docker Compose |
| [ROADMAP.md](docs/ROADMAP.md) | Planned improvements |
| [TECHNICAL.md](docs/TECHNICAL.md) | Architecture & RAG |
| [IMPLEMENTATION.md](docs/IMPLEMENTATION.md) | Extending / operating the code |
| [PORTS.md](docs/PORTS.md) | Host ports 3100–3199 |
| [QUALITY.md](docs/QUALITY.md) / [SONARQUBE_IDE.md](docs/SONARQUBE_IDE.md) | Tests & SonarLint |
| [CASE_STUDIES.md](docs/CASE_STUDIES.md) | SurfSense / Open Notebook notes |
| [HARDWARE.md](docs/HARDWARE.md) | GPU / VRAM guidance |

---

## Tests & quality

```powershell
# Backend (API should be up for live feature tests)
cd app\backend
.\.venv\Scripts\python.exe -m pytest tests -q

# Playwright (UI on :3100; uses system Chrome channel)
cd ..\frontend
$env:PLAYWRIGHT_BASE_URL="http://localhost:3100"
npx playwright test

# SonarQube
docker compose -f tools/sonarqube/docker-compose.yml up -d
# http://localhost:3190 — project key: local-notebooklm
```

---

## License & notice

Released under the **MIT License** so others can use, modify, and redistribute openly.

When forking or republishing:

1. Keep `LICENSE` and `NOTICE`
2. Do **not** claim affiliation with Google NotebookLM
3. If you vendor `case-studies/` clones, comply with **their** upstream licenses

---

## Disclaimer

“NotebookLM” is associated with Google. This project is an **unofficial**, independent local alternative and is not affiliated with, endorsed by, or sponsored by Google.
