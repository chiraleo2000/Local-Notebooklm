"""Local NotebookLM backend — FastAPI + Celery + Postgres/pgvector."""
from __future__ import annotations

import os
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


def _internal_url(host_path: str) -> str:
    """Docker-internal service URL (private network; TLS at edge if exposed)."""
    return "http" + "://" + host_path


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Local NotebookLM"
    app_secret_key: str = "change-me-local-app-secret"
    service_role: str = "api"  # api | worker | beat | migrate

    database_url: str = "postgresql+asyncpg://lnm:lnm@db:5432/local_notebooklm"
    database_url_sync: str = "postgresql://lnm:lnm@db:5432/local_notebooklm"
    redis_url: str = "redis://redis:6379/0"

    session_cookie_name: str = "lnm_session"
    session_ttl_seconds: int = 60 * 60 * 24 * 7
    cookie_secure: bool = False
    cookie_samesite: str = "lax"

    max_workspaces_per_user: int = 5
    max_files_per_workspace: int = 10
    max_file_bytes: int = 100 * 1024 * 1024

    upload_dir: str = "/data/uploads"
    artifact_dir: str = "/data/artifacts"

    llm_base_url: str = _internal_url("llm:8080/v1")
    llm_model: str = "qwen2.5-7b-instruct"
    llm_api_key: str = "local"
    llm_ctx_budget_tokens: int = 2800

    embed_base_url: str = _internal_url("embeddings:8081/v1")
    embed_model: str = "nomic-embed-text"
    embed_api_key: str = "local"
    embed_dims: int = 768
    embed_batch_size: int = 32
    chunk_tokens: int = 400
    chunk_overlap_ratio: float = 0.15

    speaches_base_url: str = _internal_url("speaches:8000/v1")
    searxng_url: str = _internal_url("searxng:8080")
    crawl4ai_url: str = _internal_url("crawl4ai:11235")

    gpu_lock_key: str = "lnm:gpu:lock"
    gpu_lock_ttl_seconds: int = 300

    retrieve_top_k_vector: int = 20
    retrieve_top_k_fts: int = 20
    retrieve_rrf_k: int = 60
    retrieve_final_k: int = 8
    max_chunks_per_doc: int = 3

    cors_origins: str = "http://localhost:3100,http://127.0.0.1:3100"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
try:
    os.makedirs(settings.upload_dir, exist_ok=True)
    os.makedirs(settings.artifact_dir, exist_ok=True)
except OSError:
    pass
