from __future__ import annotations

from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_user_by_session_token
from app.config import settings
from app.db import get_db
from app.models import User

DbDep = Annotated[AsyncSession, Depends(get_db)]
SessionCookie = Annotated[str | None, Cookie(alias=settings.session_cookie_name)]


async def get_current_user(
    db: DbDep,
    session_token: SessionCookie = None,
) -> User:
    user = await get_user_by_session_token(db, session_token or "")
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return user


def require_mfa(user: Annotated[User, Depends(get_current_user)]) -> User:
    if not user.mfa_enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="MFA enrollment required before using workspaces",
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
MfaUser = Annotated[User, Depends(require_mfa)]
