# Architecture — Local NotebookLM

Zero-vendor-API, CPU-first stack with GPU used only for llama.cpp chat. Case studies inform design; `app/` is a separate product.

Host ports: **3100–3199** — see [PORTS.md](./PORTS.md).

## Copy vs cut

### From Open Notebook (keep)
- Workspace → sources → embed → context-budgeted chat → transforms/podcasts
- API-first routers → services → domain
- Thin pipelines for ingest / ask / transform
- Chunk ~400 tokens, ~15% overlap; context budgets
- OpenAI-compatible providers (llama.cpp, Speaches)

### From SurfSense (keep)
- Celery dual queues (`fast` / `heavy`), `prefetch=1`
- Docling default ETL
- Hybrid RAG: pgvector + Postgres FTS → RRF (k=60) → chunk-id citations
- Content-hash parse/embed caches
- Service roles: `api` | `worker` | `beat` | `migrate`

### We add
- Register + password + TOTP MFA (required before workspaces)
- Quotas: 5 workspaces / 10 files / 100 MB
- Redis GPU single-flight lock for 8 GB VRAM
- Open WebUI–like chat shell
- Lite compose (no Zero, no DeepAgents, no cloud connectors)

### Cut
- SurrealDB → Postgres + pgvector
- Rocicorp Zero, Stripe, Google OAuth, cloud ETL keys
- Concurrent GPU embed + chat + TTS

## Domain model

```
User
 └── Workspace (max 5)
      ├── Source (max 10, ≤100 MB)
      │    ├── chunks + embeddings + content_hash
      │    └── status: pending|queued|parsing|embedding|ready|failed
      ├── ChatSession → messages + citation chunk_ids
      └── Job (queue id, progress, stage)
```

## Queues

| Queue | Jobs | Concurrency |
|-------|------|-------------|
| `fast` | parse, embed | prefetch=1, concurrency 2 |
| `heavy` | podcast, crawl, reindex | concurrency 1 |
| GPU lock | chat completions | max 1 active |

## Service topology

- `local-stack`: llm (CUDA), embeddings (CPU), speaches, searxng, crawl4ai, redis
- `app`: postgres+pgvector, api, worker, beat, frontend

## Quotas

| Limit | Value |
|-------|-------|
| Workspaces / user | 5 |
| Files / workspace | 10 |
| Max file size | 100 MB |
