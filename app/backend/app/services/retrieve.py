from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Chunk
from app.services.ai_client import embed_texts
from app.services.chunking import truncate_to_budget
from app.services.retrieve_rrf import rrf_fuse


@dataclass
class RetrievedChunk:
    chunk_id: str
    source_id: str
    text: str
    score: float


def hybrid_retrieve(db: Session, workspace_id: str, query: str) -> list[RetrievedChunk]:
    q_emb = embed_texts([query])[0]
    emb_literal = "[" + ",".join(str(float(x)) for x in q_emb) + "]"
    # vector
    vec_rows = db.execute(
        text(
            """
            SELECT id::text
            FROM chunks
            WHERE workspace_id = :ws AND embedding IS NOT NULL
            ORDER BY embedding <=> CAST(:emb AS vector)
            LIMIT :lim
            """
        ),
        {"ws": workspace_id, "emb": emb_literal, "lim": settings.retrieve_top_k_vector},
    ).fetchall()
    vec_ids = [r[0] for r in vec_rows]

    fts_rows = db.execute(
        text(
            """
            SELECT id::text
            FROM chunks
            WHERE workspace_id = :ws AND tsv @@ plainto_tsquery('english', :q)
            ORDER BY ts_rank_cd(tsv, plainto_tsquery('english', :q)) DESC
            LIMIT :lim
            """
        ),
        {"ws": workspace_id, "q": query, "lim": settings.retrieve_top_k_fts},
    ).fetchall()
    fts_ids = [r[0] for r in fts_rows]

    scores = rrf_fuse([vec_ids, fts_ids], k=settings.retrieve_rrf_k)
    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[: settings.retrieve_final_k * 3]
    if not ranked:
        return []

    ids = [cid for cid, _ in ranked]
    chunks = db.execute(select(Chunk).where(Chunk.id.in_(ids))).scalars().all()
    by_id = {c.id: c for c in chunks}

    # cap per source
    per_doc: dict[str, int] = {}
    out: list[RetrievedChunk] = []
    for cid, score in ranked:
        c = by_id.get(cid)
        if not c:
            continue
        n = per_doc.get(c.source_id, 0)
        if n >= settings.max_chunks_per_doc:
            continue
        per_doc[c.source_id] = n + 1
        out.append(RetrievedChunk(chunk_id=c.id, source_id=c.source_id, text=c.text, score=score))
        if len(out) >= settings.retrieve_final_k:
            break
    return out


def build_context(chunks: list[RetrievedChunk]) -> tuple[str, list[dict]]:
    parts = [f"[{i+1}] (chunk:{c.chunk_id}) {c.text}" for i, c in enumerate(chunks)]
    trimmed = truncate_to_budget(parts, settings.llm_ctx_budget_tokens)
    citations = [
        {"index": i + 1, "chunk_id": c.chunk_id, "source_id": c.source_id}
        for i, c in enumerate(chunks[: len(trimmed)])
    ]
    return "\n\n".join(trimmed), citations
