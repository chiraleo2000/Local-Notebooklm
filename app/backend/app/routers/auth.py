from __future__ import annotations

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select

from app.auth import (
    authenticate,
    create_session,
    create_user,
    decrypt_secret,
    delete_session,
    encrypt_secret,
    start_mfa_enrollment,
    validate_password_strength,
    verify_totp,
)
from app.config import settings
from app.deps import CurrentUser, DbDep, SessionCookie
from app.models import User
from app.schemas import LoginIn, MfaStartOut, MfaVerifyIn, RegisterIn, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])

_RESP_400 = {400: {"description": "Bad request"}}


@router.post("/register", response_model=UserOut, responses=_RESP_400)
async def register(body: RegisterIn, db: DbDep):
    err = validate_password_strength(body.password)
    if err:
        raise HTTPException(400, err)
    exists = await db.execute(
        select(User).where((User.email == body.email.lower()) | (User.username == body.username))
    )
    if exists.scalar_one_or_none():
        raise HTTPException(400, "Email or username already registered")
    return await create_user(db, email=body.email, username=body.username, password=body.password)


@router.post("/login", response_model=UserOut)
async def login(body: LoginIn, response: Response, db: DbDep):
    user = await authenticate(db, login=body.login, password=body.password)
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")
    raw, _ = await create_session(db, user)
    response.set_cookie(
        key=settings.session_cookie_name,
        value=raw,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.session_ttl_seconds,
        path="/",
    )
    return user


@router.post("/logout")
async def logout(
    response: Response,
    db: DbDep,
    session_token: SessionCookie = None,
):
    if session_token:
        await delete_session(db, session_token)
    response.delete_cookie(settings.session_cookie_name, path="/")
    return {"ok": True}


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUser):
    return user


@router.post("/mfa/start", response_model=MfaStartOut, responses=_RESP_400)
async def mfa_start(user: CurrentUser, db: DbDep):
    if user.mfa_enabled:
        raise HTTPException(400, "MFA already enabled")
    secret, uri = start_mfa_enrollment(user)
    user.mfa_secret_encrypted = encrypt_secret(secret)
    await db.commit()
    return MfaStartOut(secret=secret, otpauth_uri=uri)


@router.post("/mfa/verify", response_model=UserOut, responses=_RESP_400)
async def mfa_verify(
    body: MfaVerifyIn,
    user: CurrentUser,
    db: DbDep,
):
    secret = body.secret
    if not secret:
        if not user.mfa_secret_encrypted:
            raise HTTPException(400, "Start MFA enrollment first")
        secret = decrypt_secret(user.mfa_secret_encrypted)
    if not verify_totp(secret, body.code):
        raise HTTPException(400, "Invalid MFA code")
    user.mfa_secret_encrypted = encrypt_secret(secret)
    user.mfa_enabled = True
    await db.commit()
    await db.refresh(user)
    return user
