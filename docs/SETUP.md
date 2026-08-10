# Setup & installation (Docker Compose)

Zero vendor API keys on the default path.

## Resource requirements

| Profile | CPU | RAM | Disk | GPU | Notes |
|---------|-----|-----|------|-----|-------|
| **Minimum (CPU)** | 4 cores | **16 GB** | **25 GB** free | None | App + Redis/DB/Speaches; chat slow / optional without LLM GGUF |
| **Recommended** | 8+ cores | **32 GB** | **40–60 GB** | Optional | Comfortable Docling + embeddings + Speaches |
| **GPU chat (8 GB VRAM)** | 8+ cores | **32 GB** | **50–80 GB** | NVIDIA **8 GB+** | Qwen2.5-7B Q4_K_M + headroom; see [HARDWARE.md](./HARDWARE.md) |

### What uses what

| Component | Typical host | Port |
|-----------|--------------|------|
| Frontend (Next.js) | light | **3100** |
| API + Celery workers | medium CPU | **3101** |
| Postgres + pgvector | disk + RAM | **3102** |
| Redis | light | **3103** |
| llama.cpp LLM | GPU (or slow CPU) | **3104** |
| llama.cpp embeddings | CPU | **3105** |
| Speaches (TTS/STT) | CPU | **3106** |
| SearXNG | light | **3107** |
| Crawl4AI | medium CPU | **3108** |
| SonarQube (optional) | 2+ GB RAM | **3190** |

---

## Prerequisites

1. **Docker Desktop** (Compose V2) running
2. Git (to clone this repo)
3. Optional: **NVIDIA Container Toolkit** for GPU LLM
4. Ports **3100–3108** free (and **3190** if using Sonar)

```powershell
git clone https://github.com/chiraleo2000/Local-Notebooklm.git
cd Local-Notebooklm
```

---

## Run with Docker Compose (recommended)

Two compose projects share the Docker network `local-ai`.

### A) Shared AI stack (`local-stack/`)

```powershell
cd local-stack
copy .env.example .env

# CPU-friendly (no NVIDIA required for infra services)
docker compose -f docker-compose.yml -f docker-compose.cpu.yml up -d

# Optional: download GGUF models for LLM + embeddings
.\scripts\download-models.ps1
.\scripts\healthcheck.ps1
```

**With NVIDIA GPU for the LLM** (after models exist):

```powershell
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d
```

Optional Speaches voice models:

```powershell
docker compose exec speaches uv tool run speaches-cli model download speaches-ai/Kokoro-82M-v1.0-ONNX
docker compose exec speaches uv tool run speaches-cli model download Systran/faster-whisper-small
```

### B) Product app (`app/`)

```powershell
cd ..\app
copy .env.example .env
docker compose up -d --build
```

| URL | Service |
|-----|---------|
| http://localhost:3100 | **UI** |
| http://localhost:3101/health | API health |

First-user flow: **Register → MFA → workspace → upload → chat**  
Details + screenshots: [USER_GUIDE.md](./USER_GUIDE.md)

### Stop / restart

```powershell
# App
cd app
docker compose down

# Local AI stack
cd ..\local-stack
docker compose -f docker-compose.yml -f docker-compose.cpu.yml down
```

Data volumes (`pgdata`, `uploads`, Redis, etc.) persist until you `docker compose down -v`.

---

## One-shot checklist

```powershell
# From repo root
docker network create local-ai 2>$null

cd local-stack
copy .env.example .env
docker compose -f docker-compose.yml -f docker-compose.cpu.yml up -d

cd ..\app
copy .env.example .env
docker compose up -d --build

start http://localhost:3100
```

---

## Environment notes

- Copy `.env.example` → `.env` in both `local-stack/` and `app/`
- Change `APP_SECRET_KEY` for anything beyond local play
- Allowed local secrets only (no cloud LLM keys) — see [NOTICE](../NOTICE)
- Full port map: [PORTS.md](./PORTS.md)

---

## Optional: SonarQube

```powershell
docker compose -f tools/sonarqube/docker-compose.yml up -d
# http://localhost:3190  (admin/admin on first boot — change password)
```

See [SONARQUBE_IDE.md](./SONARQUBE_IDE.md).

---

## Case studies (reference only)

Not required to run the product. Clone separately if desired — [CASE_STUDIES.md](./CASE_STUDIES.md).

---

## Next steps

1. [USER_GUIDE.md](./USER_GUIDE.md) — screenshots & how to use the UI  
2. [HARDWARE.md](./HARDWARE.md) — 8 GB VRAM profile  
3. [ROADMAP.md](./ROADMAP.md) — planned improvements  
4. [TECHNICAL.md](./TECHNICAL.md) — architecture
