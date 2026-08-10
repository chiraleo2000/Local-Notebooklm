# Hardware — profiles

See also the install table in [SETUP.md](./SETUP.md).

## 8 GB VRAM chat profile

| Consumer | Device | Budget |
|----------|--------|--------|
| llama.cpp chat (Qwen2.5-7B-Instruct Q4_K_M, ctx 4096) | GPU | ~5.5–6.5 GB |
| Embeddings (nomic-embed-text GGUF) | CPU | 0 VRAM |
| Docling / Speaches / SearXNG / Crawl4AI | CPU | 0 VRAM |
| OS / display headroom | GPU | ~1.5–2.5 GB |

## Concurrency rules

- Redis GPU single-flight lock: **one** chat completion at a time
- Celery `fast` prefetch=1, concurrency 2 (CPU)
- Celery `heavy` concurrency 1 (podcast/crawl)

## Verify

```powershell
nvidia-smi
```

During chat you should see a single CUDA process for llama-server. Embeddings/OCR/TTS must not load large CUDA models.

## If OOM

- Lower `LLM_CTX_SIZE` to 2048 in `local-stack/.env`
- Or switch to a smaller GGUF (3B/7B Q3)
