# Smoke checklist — case studies on local-stack

## Shared

- [ ] `local-stack` up (`redis`, `llm`, `embeddings`, `speaches`, `searxng`, `crawl4ai`)
- [ ] `.\local-stack\scripts\healthcheck.ps1` mostly green
- [ ] No vendor API keys in any `.env`

## Open Notebook (`run/open-notebook`)

- [ ] UI http://localhost:3110
- [ ] OpenAI-Compatible credential → llm/embeddings/speaches
- [ ] Upload + chat

## SurfSense (`run/surfsense` + upstream docker)

- [ ] LOCAL auth + Docling
- [ ] Model base URL → llama.cpp
- [ ] Upload + chat with citations
