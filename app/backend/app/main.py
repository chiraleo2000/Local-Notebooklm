from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import auth, chat, sources, workspaces


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(workspaces.router, prefix="/api")
app.include_router(sources.router, prefix="/api")
app.include_router(chat.router, prefix="/api")


@app.get("/health")
async def health():
    return {"status": "ok", "service_role": settings.service_role}


@app.get("/api/metrics")
async def metrics():
    from app.gpu_lock import redis_client
    from app.schemas import MetricsOut

    held = False
    try:
        held = bool(redis_client().get(settings.gpu_lock_key))
    except Exception:
        held = False
    return MetricsOut(
        gpu_lock_held=held,
        embed_batch_size=settings.embed_batch_size,
        retrieve_final_k=settings.retrieve_final_k,
        max_workspaces_per_user=settings.max_workspaces_per_user,
        max_files_per_workspace=settings.max_files_per_workspace,
        max_file_bytes=settings.max_file_bytes,
    )
