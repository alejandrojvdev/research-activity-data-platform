"""Endpoints de registro, login y usuario actual."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
import psycopg

from app_api.auth.dependencies import get_current_active_user
from app_api.auth.models import (
    DEFAULT_USER_ROLE,
    create_user,
    get_user_by_email,
    normalize_email,
    public_user,
)
from app_api.auth.schemas import LoginRequest, RegisterRequest, TokenResponse, UserPublic
from app_api.auth.security import create_access_token, hash_password, verify_password
from app_api.db import get_connection
from etl.config import settings


router = APIRouter(prefix="/auth", tags=["auth"])


def _allowed_domains() -> set[str]:
    return {domain.strip().lower() for domain in settings.auth_allowed_domains.split(",") if domain.strip()}


def _validate_email(email: str) -> str:
    normalized = normalize_email(email)
    if "@" not in normalized or normalized.startswith("@") or normalized.endswith("@"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email no valido")
    return normalized


def _validate_allowed_domain(email: str) -> None:
    if not settings.auth_restrict_domains:
        return
    domain = email.rsplit("@", 1)[1]
    allowed_domains = _allowed_domains()
    if domain not in allowed_domains:
        readable_domains = ", ".join(sorted(allowed_domains)) or "ninguno"
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"El correo debe pertenecer a un dominio permitido: {readable_domains}",
        )


@router.post("/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
def register_user(
    payload: RegisterRequest,
    conn: psycopg.Connection = Depends(get_connection),
) -> UserPublic:
    email = _validate_email(payload.email)
    _validate_allowed_domain(email)

    if get_user_by_email(conn, email) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ya existe un usuario con ese email")

    user = create_user(
        conn,
        email=email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        role=DEFAULT_USER_ROLE,
    )
    return UserPublic(**public_user(user))


@router.post("/login", response_model=TokenResponse)
def login_user(
    payload: LoginRequest,
    conn: psycopg.Connection = Depends(get_connection),
) -> TokenResponse:
    email = _validate_email(payload.email)
    user = get_user_by_email(conn, email)
    if user is None or not verify_password(payload.password, user["hashed_password"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciales incorrectas")
    if not user["is_active"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Usuario inactivo")

    return TokenResponse(
        access_token=create_access_token(int(user["id"])),
        user=UserPublic(**public_user(user)),
    )


@router.get("/me", response_model=UserPublic)
def get_me(current_user: UserPublic = Depends(get_current_active_user)) -> UserPublic:
    return current_user

