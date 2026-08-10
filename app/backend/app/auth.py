from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import pyotp
from cryptography.fernet import Fernet
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import settings


def _fernet() -> Fernet:
    digest = hashlib.sha256(settings.app_secret_key.encode()).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def hash_password(password: str) -> str:
    raw = password.encode("utf-8")[:72]
    return bcrypt.hashpw(raw, bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    raw = password.encode("utf-8")[:72]
    try:
        return bcrypt.checkpw(raw, password_hash.encode("utf-8"))
    except ValueError:
        return False


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def encrypt_secret(plain: str) -> str:
    return _fernet().encrypt(plain.encode()).decode()


def decrypt_secret(token: str) -> str:
    return _fernet().decrypt(token.encode()).decode()


def validate_password_strength(password: str) -> Optional[str]:
    if len(password) < 8:
        return "Password must be at least 8 characters"
    if not any(c.isupper() for c in password):
        return "Password must include an uppercase letter"
    if not any(c.isdigit() for c in password):
        return "Password must include a digit"
    return None


async def create_user(db: AsyncSession, *, email: str, username: str, password: str):
    from app.models import User

    user = User(
        email=email.lower().strip(),
        username=username.strip(),
        password_hash=hash_password(password),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def authenticate(db: AsyncSession, *, login: str, password: str):
    from app.models import User

    q = select(User).where((User.email == login.lower()) | (User.username == login))
    user = (await db.execute(q)).scalar_one_or_none()
    if not user or not verify_password(password, user.password_hash):
        return None
    return user


async def create_session(db: AsyncSession, user) -> tuple[str, object]:
    from app.models import Session

    raw = secrets.token_urlsafe(32)
    sess = Session(
        user_id=user.id,
        token_hash=hash_token(raw),
        expires_at=datetime.now(timezone.utc) + timedelta(seconds=settings.session_ttl_seconds),
    )
    db.add(sess)
    await db.commit()
    return raw, sess


async def get_user_by_session_token(db: AsyncSession, token: str):
    from app.models import Session

    if not token:
        return None
    q = (
        select(Session)
        .where(Session.token_hash == hash_token(token))
        .options(selectinload(Session.user))
    )
    sess = (await db.execute(q)).scalar_one_or_none()
    if not sess:
        return None
    exp = sess.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        return None
    return sess.user


async def delete_session(db: AsyncSession, token: str) -> None:
    from app.models import Session

    q = select(Session).where(Session.token_hash == hash_token(token))
    sess = (await db.execute(q)).scalar_one_or_none()
    if sess:
        await db.delete(sess)
        await db.commit()


def start_mfa_enrollment(user) -> tuple[str, str]:
    secret = pyotp.random_base32()
    totp = pyotp.TOTP(secret)
    uri = totp.provisioning_uri(name=user.email, issuer_name=settings.app_name)
    return secret, uri


def verify_totp(secret: str, code: str) -> bool:
    return pyotp.TOTP(secret).verify(code, valid_window=1)


def constant_time_equals(a: str, b: str) -> bool:
    return hmac.compare_digest(a, b)
