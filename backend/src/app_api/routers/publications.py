"""Endpoints de publicaciones para el dashboard."""
from __future__ import annotations

from collections.abc import Iterator

from fastapi import APIRouter, Depends, HTTPException, Response
import psycopg
from pydantic import BaseModel

from app_api.auth.dependencies import get_current_active_user
from app_api.auth.schemas import UserPublic
from app_api.db import get_connection


class PublicationRow(BaseModel):
    id: int
    titulo_publicacion: str
    tipo_publicacion: str
    anio: int | None = None
    editorial: str | None = None
    doi: str | None = None


class PublicationTypeStat(BaseModel):
    tipo_publicacion: str
    total: int


class PublicationYearStat(BaseModel):
    anio: int
    total: int


router = APIRouter(prefix="/publications", tags=["publications"])


@router.get("", response_model=list[PublicationRow])
def list_publications(
    conn: psycopg.Connection = Depends(get_connection),
) -> list[PublicationRow]:
    cur = conn.execute(
        """
        SELECT
          p.id,
          p.titulo_publicacion,
          p.tipo_publicacion,
          p.anio,
          e.nombre AS editorial,
          p.doi
        FROM core.publicacion p
        LEFT JOIN core.editorial e ON e.id = p.editorial_id
        ORDER BY p.anio DESC NULLS LAST, p.titulo_publicacion ASC
        """
    )
    return [PublicationRow(**row) for row in cur.fetchall()]


@router.get("/stats/types", response_model=list[PublicationTypeStat])
def publication_types(
    conn: psycopg.Connection = Depends(get_connection),
) -> list[PublicationTypeStat]:
    cur = conn.execute(
        """
        SELECT tipo_publicacion, COUNT(*)::INTEGER AS total
        FROM core.publicacion
        GROUP BY tipo_publicacion
        ORDER BY total DESC, tipo_publicacion ASC
        """
    )
    return [PublicationTypeStat(**row) for row in cur.fetchall()]


@router.get("/stats/years", response_model=list[PublicationYearStat])
def publication_years(
    conn: psycopg.Connection = Depends(get_connection),
) -> list[PublicationYearStat]:
    cur = conn.execute(
        """
        SELECT anio, COUNT(*)::INTEGER AS total
        FROM core.publicacion
        WHERE anio IS NOT NULL
        GROUP BY anio
        ORDER BY anio ASC
        """
    )
    return [PublicationYearStat(**row) for row in cur.fetchall()]


@router.delete("/{publication_id}", status_code=204)
def delete_publication(
    publication_id: int,
    conn: psycopg.Connection = Depends(get_connection),
    _current_user: UserPublic = Depends(get_current_active_user),
) -> Response:
    cur = conn.execute(
        """
        DELETE FROM core.publicacion
        WHERE id = %s
        RETURNING id
        """,
        (publication_id,),
    )
    deleted = cur.fetchone()
    if deleted is None:
        raise HTTPException(status_code=404, detail="La publicacion no existe")
    return Response(status_code=204)
