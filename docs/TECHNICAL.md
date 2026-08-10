# Technical Documentation

## 1. Purpose
Local NotebookLM is a self-hosted research assistant: upload documents into workspaces, retrieve with hybrid RAG, chat with citations, and generate podcasts/summaries — with **zero vendor API keys** on the default path.

## 2. High-level architecture

```
Browser (Next.js :3100)
    │  REST + SSE cookies
    ▼
FastAPI API (:3101)
    ├── Auth (register/login/MFA sessions)
    ├── Workspaces / Sources / Jobs / Chat
    └── Enqueue Celery tasks
         │
         ▼
Redis (:3103) ── queues fast/heavy + GPU lock
         │
         ▼
Celery worker
    ├── Docling/pypdf parse (CPU)
    ├── llama.cpp embeddings (:3105, CPU)
    ├── Speaches TTS (:3106, CPU)
    └── Crawl4AI / SearXNG (CPU)

Postgres + pgvector (:3102)
llama.cpp LLM (:3104, GPU preferred, serialized)
```

## 3. Components

| Layer | Tech | Responsibility |
|-------|------|----------------|
| Frontend | Next.js 15 App Router | Open WebUI–like chat shell, MFA enroll UI |
| API | FastAPI + SQLAlchemy async | AuthZ, quotas, SSE chat |
| Worker | Celery + Redis | Ingest, embed, podcast, web crawl |
| DB | Postgres 17 + pgvector | Users, workspaces, chunks, FTS, vectors |
| LLM | llama.cpp OpenAI `/v1` | Chat completions (GPU lock) |
| Embed | llama.cpp `--embedding` | Vectors on CPU |
| Speech | Speaches CPU | TTS (podcast) / STT ready |
| Search | SearXNG + Crawl4AI | Optional web sources |

## 4. Domain model
- **User** — credentials, TOTP MFA secret (Fernet-encrypted)
- **Workspace** — max 5 per user
- **Source** — file/URL; status machine `pending→queued→parsing→embedding→ready|failed`
- **Chunk** — text + `tsv` + `embedding` (768-d for nomic)
- **ChatSession / ChatMessage** — messages + citation JSON
- **Job** — Celery tracking (progress/stage)

## 5. Auth & security
- Password hashing: **bcrypt** (72-byte truncate)
- Sessions: random token, SHA-256 stored, HTTP-only cookie
- MFA: TOTP; workspace APIs require `mfa_enabled`
- Upload: sanitize filenames; max 100 MB; max 10 files/workspace
- Web ingest: SSRF blocklist (localhost, private IPs, `.local`/`.internal`)
- Chat LLM: Redis single-flight GPU lock

## 6. RAG pipeline
1. Parse document → markdown/text  
2. Chunk ~400 tokens, 15% overlap  
3. Batch embed → pgvector  
4. Query: vector top-k ∥ FTS top-k → **RRF (k=60)** → cap chunks/doc  
5. Context budget truncate → system prompt with `[n]` markers → SSE tokens  

## 7. Queues
| Queue | Tasks | Notes |
|-------|-------|-------|
| `fast` | ingest parse/embed | prefetch=1 |
| `heavy` | podcast, web ingest | concurrency low |
| GPU lock | chat completions | max 1 |

## 8. Ports
See [PORTS.md](./PORTS.md). Host range **3100–3199**.

## 9. Non-goals (v1)
- Merging SurfSense/Open Notebook codebases
- Cloud OAuth / Stripe / Rocicorp Zero
- Concurrent multi-model GPU loading
