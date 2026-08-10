# Comparison — case studies vs product app

| Capability | SurfSense (study) | Open Notebook (study) | `app/` product |
|------------|-------------------|------------------------|----------------|
| Local llama.cpp | Via OpenAI-compat | Via OpenAI-compat | Hard-wired |
| Docling ingest | Yes | content-core | Yes (worker) |
| Hybrid RRF citations | Yes | vector+FTS ask | Yes |
| Dual job queues | Celery | surreal-commands | Celery fast/heavy |
| Register + MFA | No | No | Yes (TOTP required) |
| Hard quotas 5/10/100MB | No | No | Yes |
| Open WebUI-like UX | Different | Different | Yes |
| Zero vendor API keys path | Documented in `run/` | Documented in `run/` | Default |
| Merged into product? | **No** | **No** | N/A |

Use case studies to learn patterns; run the product at http://localhost:3100.
