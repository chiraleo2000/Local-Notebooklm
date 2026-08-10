from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import SyncSessionLocal
from app.deps import DbDep, MfaUser
from app.models import ChatMessage, ChatSession
from app.routers.workspaces import get_owned_workspace
from app.schemas import ChatCreateIn, ChatMessageIn, ChatOut
from app.services.ai_client import chat_completion_stream
from app.services.retrieve import build_context, hybrid_retrieve

router = APIRouter(tags=["chat"])

_RESP_404 = {404: {"description": "Not found"}}


@router.get("/workspaces/{workspace_id}/chats", response_model=list[ChatOut])
async def list_chats(workspace_id: str, user: MfaUser, db: DbDep):
    await get_owned_workspace(db, user, workspace_id)
    rows = (
        await db.execute(
            select(ChatSession)
            .where(ChatSession.workspace_id == workspace_id, ChatSession.user_id == user.id)
            .order_by(ChatSession.created_at.desc())
        )
    ).scalars().all()
    return rows


@router.post("/workspaces/{workspace_id}/chats", response_model=ChatOut)
async def create_chat(
    workspace_id: str,
    body: ChatCreateIn,
    user: MfaUser,
    db: DbDep,
):
    await get_owned_workspace(db, user, workspace_id)
    chat = ChatSession(workspace_id=workspace_id, user_id=user.id, title=body.title)
    db.add(chat)
    await db.commit()
    await db.refresh(chat)
    return chat


@router.post("/chats/{chat_id}/messages", responses=_RESP_404)
async def send_message(
    chat_id: str,
    body: ChatMessageIn,
    user: MfaUser,
    db: DbDep,
):
    chat = await db.get(ChatSession, chat_id)
    if not chat or chat.user_id != user.id:
        raise HTTPException(404, "Chat not found")
    await get_owned_workspace(db, user, chat.workspace_id)

    user_msg = ChatMessage(chat_id=chat.id, role="user", content=body.content)
    db.add(user_msg)
    await db.commit()

    sync: Session = SyncSessionLocal()
    try:
        chunks = hybrid_retrieve(sync, chat.workspace_id, body.content)
        context, citations = build_context(chunks)
    finally:
        sync.close()

    system = (
        "You are Local NotebookLM. Answer using ONLY the provided sources. "
        "Cite sources as [n] matching the context markers. If unsure, say you don't know."
    )
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": f"Sources:\n{context}\n\nQuestion: {body.content}"},
    ]

    async def event_gen_persist():
        yield f"data: {json.dumps({'type': 'citations', 'citations': citations})}\n\n"
        full: list[str] = []
        try:
            for payload in chat_completion_stream(messages):
                try:
                    data = json.loads(payload)
                    delta = data["choices"][0].get("delta", {}).get("content") or ""
                except Exception:
                    delta = ""
                if delta:
                    full.append(delta)
                    yield f"data: {json.dumps({'type': 'token', 'token': delta})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'error': str(e)})}\n\n"
            return
        answer = "".join(full)
        asst = ChatMessage(
            chat_id=chat.id,
            role="assistant",
            content=answer,
            citations={"items": citations},
        )
        db.add(asst)
        await db.commit()
        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(event_gen_persist(), media_type="text/event-stream")
