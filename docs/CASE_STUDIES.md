# Case Studies (Reference Only)

SurfSense and Open Notebook are **independent study bases**. They are **not merged** into `app/`. Patterns are documented in [ARCHITECTURE.md](./ARCHITECTURE.md) and reused by design, not by copying their codebases into the product.

`case-studies/` is **gitignored** in this repository. Clone locally if you want to compare:

```powershell
mkdir case-studies -Force
git clone --depth 1 https://github.com/MODSetter/SurfSense.git case-studies/SurfSense
git clone --depth 1 https://github.com/lfnovo/open-notebook.git case-studies/open-notebook
```

| Base | Path | Notes |
|------|------|-------|
| SurfSense (A) | `case-studies/SurfSense` | Reference only |
| Open Notebook (B) | `case-studies/open-notebook` | Reference only |

Upstream:
- https://github.com/MODSetter/SurfSense
- https://github.com/lfnovo/open-notebook

## NotebookLM feature map

| NotebookLM-like feature | SurfSense | Open Notebook | Our `app/` |
|-------------------------|-----------|---------------|------------|
| Workspaces / notebooks | Search spaces | Notebooks | Workspaces (max 5/user) |
| Multi-source ingest | Docling + connectors | Sources + content-core | Docling + optional web |
| Cited RAG chat | Hybrid RRF + chunk IDs | Vector + FTS ask/chat | Hybrid RRF + citations |
| Audio overview | Local TTS options | Multi-speaker podcasts | Heavy-queue podcast |
| Transforms / study guides | Agent tools | Transformations | Summary + podcast jobs |
| Local models | Ollama / OpenAI-compat | Ollama / OpenAI-compat | llama.cpp only (default) |
| Multi-user MFA | No MFA | Shared password | Register + TOTP MFA |
| Hard file quotas | Credit-oriented | None | 10 files × 100 MB |
| Job queue | Celery dual queues | surreal-commands | Celery fast/heavy |

## Wiring for comparison

See `run/open-notebook/` and `run/surfsense/` for compose overrides that attach each case study to `local-stack/` without cloud API keys.
