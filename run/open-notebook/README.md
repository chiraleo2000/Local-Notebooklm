# Open Notebook case study (reference only — not the product)

## Bring-up

1. Start shared stack:
   ```powershell
   cd ../..\local-stack
   copy .env.example .env
   .\scripts\download-models.ps1
   docker compose up -d
   ```
2. Start this case study:
   ```powershell
   copy .env.example .env
   docker compose up -d
   ```
3. Open http://localhost:3110
4. Settings → API Keys → Add **OpenAI-Compatible**:
   - LLM: `http://llm:8080/v1`
   - Embedding: `http://embeddings:8081/v1`
   - TTS/STT: `http://speaches:8000/v1`
   - API key: `local`
5. Discover/register models; set defaults.

Host ports (3100–3199): UI **3110**, API **3111**, SurrealDB **3112**. See `docs/PORTS.md`.

## Smoke checklist

- [ ] No OpenAI/Anthropic/ElevenLabs keys set
- [ ] Create notebook, upload PDF
- [ ] Chat returns answer with source context
- [ ] Optional: podcast job via Speaches

## Notes

Ollama is intentionally removed; llama.cpp from `local-stack` is the LLM.
