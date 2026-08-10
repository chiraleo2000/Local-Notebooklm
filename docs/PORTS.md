# Host ports (3100–3199)

All published host ports are in **3100–3199**. Container-internal ports are unchanged for Docker DNS.

| Service | Host port | Container | Notes |
|---------|-----------|-----------|--------|
| Frontend (app) | **3100** | 3000 | http://localhost:3100 |
| API (app) | **3101** | 8000 | http://localhost:3101 |
| Postgres | **3102** | 5432 | local tools only |
| Redis | **3103** | 6379 | local tools only |
| llama.cpp LLM | **3104** | 8080 | http://localhost:3104/v1 |
| Embeddings | **3105** | 8081 | http://localhost:3105/v1 |
| Speaches | **3106** | 8000 | http://localhost:3106/v1 |
| SearXNG | **3107** | 8080 | http://localhost:3107 |
| Crawl4AI | **3108** | 11235 | http://localhost:3108 |
| Open Notebook UI | **3110** | 8502 | case study |
| Open Notebook API | **3111** | 5055 | case study |
| SurrealDB | **3112** | 8000 | case study (localhost only) |

Reserved: **3109**, **3113–3199** for future services.
