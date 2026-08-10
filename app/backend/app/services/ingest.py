from __future__ import annotations

import hashlib
import os
import traceback
from pathlib import Path

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.config import settings
from app.db import SyncSessionLocal
from app.models import Job, JobStatus, Source, SourceStatus, Chunk
from app.services.ai_client import chat_completion, crawl_url, embed_texts, searx_search, tts_speak
from app.services.chunking import chunk_text


def _update_job(db: Session, job_id: str, **kwargs) -> None:
    job = db.get(Job, job_id)
    if not job:
        return
    for k, v in kwargs.items():
        setattr(job, k, v)
    db.commit()


def _update_source(db: Session, source_id: str, **kwargs) -> None:
    src = db.get(Source, source_id)
    if not src:
        return
    for k, v in kwargs.items():
        setattr(src, k, v)
    db.commit()


def parse_document(path: str) -> str:
    """Best-effort local parse: Docling if available, else plain/pdfminer/fallback."""
    suffix = Path(path).suffix.lower()
    try:
        from docling.document_converter import DocumentConverter

        conv = DocumentConverter()
        result = conv.convert(path)
        return result.document.export_to_markdown()
    except Exception:
        pass
    if suffix in {".txt", ".md", ".csv", ".json"}:
        return Path(path).read_text(encoding="utf-8", errors="ignore")
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader

            reader = PdfReader(path)
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception:
            pass
    return Path(path).read_text(encoding="utf-8", errors="ignore")


def ingest_source(job_id: str, source_id: str) -> dict:
    db = SyncSessionLocal()
    try:
        src = db.get(Source, source_id)
        if not src:
            raise ValueError("Source not found")

        # content-hash cache: if ready chunks exist for same hash in workspace, clone
        existing = db.execute(
            select(Source).where(
                Source.workspace_id == src.workspace_id,
                Source.content_hash == src.content_hash,
                Source.status == SourceStatus.ready.value,
                Source.id != src.id,
            )
        ).scalar_one_or_none()
        if existing and existing.full_text:
            _update_job(db, job_id, status=JobStatus.running.value, stage="cache_hit", progress=50)
            _update_source(db, source_id, full_text=existing.full_text, status=SourceStatus.embedding.value)
            # re-use text path below for embed of this source id
            text_body = existing.full_text
        else:
            _update_job(db, job_id, status=JobStatus.running.value, stage="parsing", progress=10)
            _update_source(db, source_id, status=SourceStatus.parsing.value)
            text_body = parse_document(src.storage_path)
            _update_source(db, source_id, full_text=text_body, status=SourceStatus.embedding.value)

        _update_job(db, job_id, stage="embedding", progress=40)
        # clear old chunks
        for ch in db.execute(select(Chunk).where(Chunk.source_id == source_id)).scalars().all():
            db.delete(ch)
        db.commit()

        pieces = chunk_text(text_body, settings.chunk_tokens, settings.chunk_overlap_ratio)
        embeddings = embed_texts(pieces) if pieces else []
        for i, (piece, emb) in enumerate(zip(pieces, embeddings)):
            chunk = Chunk(
                source_id=source_id,
                workspace_id=src.workspace_id,
                chunk_index=i,
                text=piece,
                embedding=emb,
            )
            db.add(chunk)
        db.commit()

        # refresh tsv
        db.execute(
            text(
                """
                UPDATE chunks
                SET tsv = to_tsvector('english', coalesce(text, ''))
                WHERE source_id = :sid
                """
            ),
            {"sid": source_id},
        )
        db.commit()

        _update_source(db, source_id, status=SourceStatus.ready.value, error=None)
        _update_job(
            db,
            job_id,
            status=JobStatus.succeeded.value,
            stage="ready",
            progress=100,
            result={"chunks": len(pieces)},
        )
        return {"chunks": len(pieces)}
    except Exception as e:
        db.rollback()
        _update_source(db, source_id, status=SourceStatus.failed.value, error=str(e))
        _update_job(db, job_id, status=JobStatus.failed.value, stage="failed", error=str(e))
        raise
    finally:
        db.close()


def generate_podcast(job_id: str, workspace_id: str) -> dict:
    db = SyncSessionLocal()
    try:
        _update_job(db, job_id, status=JobStatus.running.value, stage="outline", progress=10)
        sources = db.execute(
            select(Source).where(
                Source.workspace_id == workspace_id, Source.status == SourceStatus.ready.value
            )
        ).scalars().all()
        corpus = "\n\n".join((s.full_text or "")[:4000] for s in sources)[:12000]
        outline = chat_completion(
            [
                {
                    "role": "system",
                    "content": "You write a short two-host podcast script (~400 words) summarizing the sources. Mark speakers as Host A: and Host B:.",
                },
                {"role": "user", "content": corpus or "No sources."},
            ]
        )
        _update_job(db, job_id, stage="tts", progress=60)
        out_path = os.path.join(settings.artifact_dir, f"podcast_{job_id}.mp3")
        try:
            tts_speak(outline[:2000], out_path)
        except Exception:
            # fallback: store script only
            out_path = os.path.join(settings.artifact_dir, f"podcast_{job_id}.txt")
            Path(out_path).write_text(outline, encoding="utf-8")
        result = {"script": outline, "artifact": out_path}
        _update_job(db, job_id, status=JobStatus.succeeded.value, stage="done", progress=100, result=result)
        return result
    except Exception as e:
        _update_job(db, job_id, status=JobStatus.failed.value, stage="failed", error=str(e) + "\n" + traceback.format_exc())
        raise
    finally:
        db.close()


def ingest_web(job_id: str, source_id: str, url: str) -> dict:
    from app.services.security import validate_public_http_url

    err = validate_public_http_url(url)
    if err:
        raise ValueError(err)

    db = SyncSessionLocal()
    try:
        _update_job(db, job_id, status=JobStatus.running.value, stage="crawl", progress=10)
        markdown = crawl_url(url)
        path = os.path.join(settings.upload_dir, f"{source_id}.md")
        Path(path).write_text(markdown, encoding="utf-8")
        content_hash = hashlib.sha256(markdown.encode()).hexdigest()
        _update_source(
            db,
            source_id,
            storage_path=path,
            size_bytes=len(markdown.encode()),
            content_hash=content_hash,
            source_url=url,
            status=SourceStatus.queued.value,
        )
        db.close()
        return ingest_source(job_id, source_id)
    except Exception as e:
        _update_source(db, source_id, status=SourceStatus.failed.value, error=str(e))
        _update_job(db, job_id, status=JobStatus.failed.value, error=str(e))
        raise
    finally:
        try:
            db.close()
        except Exception:
            pass


def file_sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()
