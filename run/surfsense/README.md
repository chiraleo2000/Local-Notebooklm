# SurfSense case study (reference only — not the product)

## Bring-up

1. Start `local-stack` (see `../../local-stack`).
2. Follow official SurfSense Docker install under `../../case-studies/SurfSense/docker`.
3. Set env from `.env.example` in this folder:
   - `AUTH_TYPE=LOCAL`
   - `ETL_SERVICE=DOCLING`
   - `EMBEDDING_BASE_URL=http://embeddings:8081/v1` (join `local-ai` network)
4. Connect backend to `local-ai` network so `llm` / `embeddings` resolve.
5. In UI Models: OpenAI-compatible base `http://llm:8080/v1` (or `http://host.docker.internal:3104/v1` from host), key `local`.

## Smoke checklist

- [ ] No Unstructured / LlamaCloud / OpenAI cloud keys
- [ ] Upload PDF via Docling
- [ ] Chat with citations from local llama.cpp
- [ ] Optional connectors (Drive/Slack) left disabled for zero-API study

## Notes

Full compose lives in the upstream clone; this directory only documents the zero-API attachment to `local-stack`.
