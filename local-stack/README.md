# local-stack

Shared zero-API AI services on Docker network `local-ai`.
Host ports are in **3100–3199** (see [docs/PORTS.md](../docs/PORTS.md)).

| Service | Host port | Device |
|---------|-----------|--------|
| llm (llama.cpp) | 3104 | CPU default / GPU via overlay |
| embeddings | 3105 | CPU |
| speaches | 3106 | CPU |
| searxng | 3107 | CPU |
| crawl4ai | 3108 | CPU |
| redis | 3103 | CPU |

```powershell
copy .env.example .env
.\scripts\download-models.ps1
# CPU (default):
docker compose up -d
# NVIDIA GPU:
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d
.\scripts\healthcheck.ps1
```
