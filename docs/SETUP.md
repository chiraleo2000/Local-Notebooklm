# Local NotebookLM Setup (zero vendor API keys)

## Prerequisites

- Docker Desktop with Compose
- NVIDIA GPU + NVIDIA Container Toolkit (optional). GPU: `docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d` in `local-stack/`. CPU is the default compose.
- ~40–60 GB disk for models/images
- 32 GB system RAM recommended (16 GB floor)

## 1. Shared AI stack

```powershell
cd local-stack
copy .env.example .env
.\scripts\download-models.ps1
docker compose up -d
.\scripts\healthcheck.ps1
```

Optional Speaches models:

```powershell
docker compose exec speaches uv tool run speaches-cli model download speaches-ai/Kokoro-82M-v1.0-ONNX
docker compose exec speaches uv tool run speaches-cli model download Systran/faster-whisper-small
```

## 2. Product app

```powershell
cd ..\app
copy .env.example .env
docker compose up -d --build
```

- UI: http://localhost:3100
- API: http://localhost:3101/health

Flow: **Register → Login → MFA (TOTP) → create workspace (max 5) → upload (max 10 × 100 MB) → chat**

Host ports are all in **3100–3199**. See [PORTS.md](./PORTS.md).

## 3. Case studies (reference only)

- Open Notebook: `run/open-notebook/README.md`
- SurfSense: `run/surfsense/README.md`
- Smoke checklist: `run/SMOKE_CHECKLIST.md`

These are **not** merged into `app/`.

## Secrets allowed (local only)

- `APP_SECRET_KEY`
- `OPEN_NOTEBOOK_ENCRYPTION_KEY` (case study)
- Dummy `local` bearer for llama.cpp / Speaches

**No** OpenAI, Anthropic, Gemini, ElevenLabs, Unstructured, or LlamaCloud keys.
