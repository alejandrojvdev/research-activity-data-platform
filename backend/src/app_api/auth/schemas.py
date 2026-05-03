"""Contratos de autenticacion expuestos por FastAPI."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app_api.auth.models import UserRole


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=320)
    password: str = Field(..., min_length=8, max_length=72)
    full_name: str | None = Field(default=None, max_length=200)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=320)
    password: str = Field(..., min_length=1, max_length=72)


class UserPublic(BaseModel):
    id: int
    email: str
    full_name: str | None = None
    role: UserRole
    is_active: bool = True
    created_at: datetime | None = None
    updated_at: datetime | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic
