from __future__ import annotations

import uuid
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, File, HTTPException, UploadFile
from sqlalchemy import func, select

from app.config import settings
from app.deps import DbDep, MfaUser
from app.models import Job, JobStatus, Source, SourceStatus
from app.routers.workspaces import get_owned_workspace
from app.schemas import JobOut, SourceOut, WebSourceIn
from app.services.ingest import file_sha256
from app.services.security import sanitize_filename, validate_public_http_url
from app.workers.tasks import ingest_source_task, podcast_task, web_ingest_task

router = APIRouter(tags=["sources"])

_RESP_400 = {400: {"description": "Bad request"}}
_RESP_404 = {404: {"description": "Not found"}}


@router.get("/workspaces/{workspace_id}/sources", response_model=list[SourceOut])
async def list_sources(workspace_id: str, user: MfaUser, db: DbDep):
    await get_owned_workspace(db, user, workspace_id)
    rows = (
        await db.execute(select(Source).where(Source.workspace_id == workspace_id).order_by(Source.created_at))
    ).scalars().all()
    return rows


@router.post("/workspaces/{workspace_id}/sources", response_model=SourceOut, responses=_RESP_400)
async def upload_source(
    workspace_id: str,
    file: Annotated[UploadFile, File()],
    user: MfaUser,
    db: DbDep,
):
    await get_owned_workspace(db, user, workspace_id)
    count = (
        await db.execute(select(func.count()).select_from(Source).where(Source.workspace_id == workspace_id))
    ).scalar_one()
    if count >= settings.max_files_per_workspace:
        raise HTTPException(400, f"File limit reached ({settings.max_files_per_workspace} per workspace)")

    # size via content-length if present
    cl = file.headers.get("content-length")
    if cl and int(cl) > settings.max_file_bytes:
        raise HTTPException(400, f"File exceeds {settings.max_file_bytes} bytes")

    source_id = str(uuid.uuid4())
    safe_name = sanitize_filename(file.filename or "upload.bin")
    dest_dir = Path(settings.upload_dir) / workspace_id
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"{source_id}_{safe_name}"
    size = 0
    with dest.open("wb") as out:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > settings.max_file_bytes:
                out.close()
                dest.unlink(missing_ok=True)
                raise HTTPException(400, f"File exceeds {settings.max_file_bytes} bytes")
            out.write(chunk)

    digest = file_sha256(str(dest))
    src = Source(
        id=source_id,
        workspace_id=workspace_id,
        filename=safe_name,
        content_type=file.content_type or "application/octet-stream",
        size_bytes=size,
        storage_path=str(dest),
        content_hash=digest,
        status=SourceStatus.queued.value,
    )
    db.add(src)
    await db.flush()
    job = Job(
        workspace_id=workspace_id,
        user_id=user.id,
        job_type="ingest",
        status=JobStatus.queued.value,
        stage="queued",
        source_id=source_id,
    )
    db.add(job)
    await db.commit()
    await db.refresh(src)
    await db.refresh(job)

    async_result = ingest_source_task.delay(job.id, source_id)
    job.celery_task_id = async_result.id
    await db.commit()
    return src


@router.post("/workspaces/{workspace_id}/sources/web", response_model=SourceOut, responses=_RESP_400)
async def add_web_source(
    workspace_id: str,
    body: WebSourceIn,
    user: MfaUser,
    db: DbDep,
):
    await get_owned_workspace(db, user, workspace_id)
    count = (
        await db.execute(select(func.count()).select_from(Source).where(Source.workspace_id == workspace_id))
    ).scalar_one()
    if count >= settings.max_files_per_workspace:
        raise HTTPException(400, f"File limit reached ({settings.max_files_per_workspace} per workspace)")

    url_err = validate_public_http_url(body.url)
    if url_err:
        raise HTTPException(400, url_err)

    source_id = str(uuid.uuid4())
    src = Source(
        id=source_id,
        workspace_id=workspace_id,
        filename=sanitize_filename(body.filename or body.url),
        content_type="text/markdown",
        size_bytes=0,
        storage_path="",
        content_hash=str(uuid.uuid4()).replace("-", ""),
        status=SourceStatus.queued.value,
        source_url=body.url,
    )
    db.add(src)
    await db.flush()
    job = Job(
        workspace_id=workspace_id,
        user_id=user.id,
        job_type="web_ingest",
        status=JobStatus.queued.value,
        stage="queued",
        source_id=source_id,
    )
    db.add(job)
    await db.commit()
    await db.refresh(src)
    await db.refresh(job)
    async_result = web_ingest_task.delay(job.id, source_id, body.url)
    job.celery_task_id = async_result.id
    await db.commit()
    return src


@router.get("/workspaces/{workspace_id}/jobs", response_model=list[JobOut])
async def list_jobs(workspace_id: str, user: MfaUser, db: DbDep):
    await get_owned_workspace(db, user, workspace_id)
    rows = (
        await db.execute(
            select(Job).where(Job.workspace_id == workspace_id).order_by(Job.created_at.desc()).limit(50)
        )
    ).scalars().all()
    return rows


@router.get("/jobs/{job_id}", response_model=JobOut, responses=_RESP_404)
async def get_job(job_id: str, user: MfaUser, db: DbDep):
    job = await db.get(Job, job_id)
    if not job or job.user_id != user.id:
        raise HTTPException(404, "Job not found")
    return job


@router.post("/workspaces/{workspace_id}/podcast", response_model=JobOut)
async def start_podcast(workspace_id: str, user: MfaUser, db: DbDep):
    await get_owned_workspace(db, user, workspace_id)
    job = Job(
        workspace_id=workspace_id,
        user_id=user.id,
        job_type="podcast",
        status=JobStatus.queued.value,
        stage="queued",
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)
    async_result = podcast_task.delay(job.id, workspace_id)
    job.celery_task_id = async_result.id
    await db.commit()
    return job
