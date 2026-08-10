from __future__ import annotations

from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.deps import DbDep, MfaUser
from app.models import Source, User, Workspace
from app.schemas import WorkspaceIn, WorkspaceOut

router = APIRouter(prefix="/workspaces", tags=["workspaces"])

_RESP_400 = {400: {"description": "Bad request"}}
_RESP_404 = {404: {"description": "Not found"}}


@router.get("", response_model=list[WorkspaceOut])
async def list_workspaces(user: MfaUser, db: DbDep):
    rows = (
        await db.execute(select(Workspace).where(Workspace.user_id == user.id).order_by(Workspace.created_at))
    ).scalars().all()
    out: list[WorkspaceOut] = []
    for w in rows:
        count = (
            await db.execute(select(func.count()).select_from(Source).where(Source.workspace_id == w.id))
        ).scalar_one()
        out.append(
            WorkspaceOut(
                id=w.id,
                name=w.name,
                description=w.description,
                created_at=w.created_at,
                file_count=count,
            )
        )
    return out


@router.post("", response_model=WorkspaceOut, responses=_RESP_400)
async def create_workspace(body: WorkspaceIn, user: MfaUser, db: DbDep):
    count = (
        await db.execute(select(func.count()).select_from(Workspace).where(Workspace.user_id == user.id))
    ).scalar_one()
    if count >= settings.max_workspaces_per_user:
        raise HTTPException(400, f"Workspace limit reached ({settings.max_workspaces_per_user})")
    w = Workspace(user_id=user.id, name=body.name, description=body.description)
    db.add(w)
    await db.commit()
    await db.refresh(w)
    return WorkspaceOut(
        id=w.id, name=w.name, description=w.description, created_at=w.created_at, file_count=0
    )


@router.delete("/{workspace_id}", responses=_RESP_404)
async def delete_workspace(workspace_id: str, user: MfaUser, db: DbDep):
    w = await db.get(Workspace, workspace_id)
    if not w or w.user_id != user.id:
        raise HTTPException(404, "Workspace not found")
    await db.delete(w)
    await db.commit()
    return {"ok": True}


async def get_owned_workspace(db: AsyncSession, user: User, workspace_id: str) -> Workspace:
    w = await db.get(Workspace, workspace_id)
    if not w or w.user_id != user.id:
        raise HTTPException(404, "Workspace not found")
    return w
