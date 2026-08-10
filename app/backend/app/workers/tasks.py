from __future__ import annotations

from celery import Celery

from app.config import settings

celery_app = Celery("lnm", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.update(
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    task_routes={
        "app.workers.tasks.ingest_source_task": {"queue": "fast"},
        "app.workers.tasks.ping_task": {"queue": "fast"},
        "app.workers.tasks.podcast_task": {"queue": "heavy"},
        "app.workers.tasks.web_ingest_task": {"queue": "heavy"},
    },
    beat_schedule={
        "ping-every-hour": {
            "task": "app.workers.tasks.ping_task",
            "schedule": 3600.0,
        }
    },
)


@celery_app.task(name="app.workers.tasks.ping_task")
def ping_task() -> str:
    return "pong"


@celery_app.task(name="app.workers.tasks.ingest_source_task")
def ingest_source_task(job_id: str, source_id: str) -> dict:
    from app.services.ingest import ingest_source

    return ingest_source(job_id, source_id)


@celery_app.task(name="app.workers.tasks.podcast_task")
def podcast_task(job_id: str, workspace_id: str) -> dict:
    from app.services.ingest import generate_podcast

    return generate_podcast(job_id, workspace_id)


@celery_app.task(name="app.workers.tasks.web_ingest_task")
def web_ingest_task(job_id: str, source_id: str, url: str) -> dict:
    from app.services.ingest import ingest_web

    return ingest_web(job_id, source_id, url)
