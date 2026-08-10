from __future__ import annotations

from datetime import datetime
from typing import Any, Optional
import re

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.auth import validate_password_strength


class RegisterIn(BaseModel):
    email: EmailStr
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("username")
    @classmethod
    def username_safe(cls, v: str) -> str:
        if not re.fullmatch(r"[A-Za-z0-9_\-\.]+", v):
            raise ValueError("Username may only contain letters, numbers, _ - .")
        return v

    @field_validator("password")
    @classmethod
    def password_strong(cls, v: str) -> str:
        err = validate_password_strength(v)
        if err:
            raise ValueError(err)
        return v


class LoginIn(BaseModel):
    login: str
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    username: str
    mfa_enabled: bool


class MfaStartOut(BaseModel):
    secret: str
    otpauth_uri: str


class MfaVerifyIn(BaseModel):
    code: str
    secret: str | None = None


class WorkspaceIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = ""


class WorkspaceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str
    created_at: datetime
    file_count: int = 0


class SourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    size_bytes: int
    status: str
    error: Optional[str] = None
    source_url: Optional[str] = None
    created_at: datetime


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    job_type: str
    status: str
    stage: str
    progress: int
    source_id: Optional[str] = None
    error: Optional[str] = None
    result: Optional[dict[str, Any]] = None
    created_at: datetime


class ChatCreateIn(BaseModel):
    title: str = "New chat"


class ChatOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    created_at: datetime


class ChatMessageIn(BaseModel):
    content: str = Field(min_length=1)


class WebSourceIn(BaseModel):
    url: str
    filename: str | None = None


class MetricsOut(BaseModel):
    gpu_lock_held: bool
    embed_batch_size: int
    retrieve_final_k: int
    max_workspaces_per_user: int
    max_files_per_workspace: int
    max_file_bytes: int
