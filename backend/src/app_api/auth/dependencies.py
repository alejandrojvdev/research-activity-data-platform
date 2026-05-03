"""Dependencias reutilizables para usuarios autenticados y roles."""
from __future__ import annotations

from collections.abc import Callable

import jwt
import psycopg
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from app_api.auth.models import UserRole, get_user_by_id, public_user
from app_api.auth.schemas import UserPublic
from app_api.auth.security import decode_access_token
from app_api.db import get_connection


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def _credentials_error() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudo validar la sesion",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    token: str = Depends(oauth2_scheme),
    conn: psycopg.Connection = Depends(get_connection),
) -> UserPublic:
    try:
        payload = decode_access_token(token)
        user_id = int(payload.get("sub", ""))
    except (ValueError, jwt.PyJWTError) as exc:
        raise _credentials_error() from exc

    user = get_user_by_id(conn, user_id)
    if user is None:
        raise _credentials_error()
    return UserPublic(**public_user(user))


def get_current_active_user(current_user: UserPublic = Depends(get_current_user)) -> UserPublic:
    if not current_user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Usuario inactivo")
    return current_user


def require_roles(*roles: UserRole | str) -> Callable[[UserPublic], UserPublic]:
    allowed_roles = {role.value if isinstance(role, UserRole) else role for role in roles}

    def dependency(current_user: UserPublic = Depends(get_current_active_user)) -> UserPublic:
        if current_user.role.value not in allowed_roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permisos insuficientes")
        return current_user

    return dependency

