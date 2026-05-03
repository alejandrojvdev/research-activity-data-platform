"""Endpoints para revision manual de posibles autores duplicados."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
import psycopg
from pydantic import BaseModel

from app_api.auth.dependencies import get_current_active_user
from app_api.db import get_connection
from etl.load_core.loader import (
    discard_manual_identity_candidate,
    keep_manual_identity_candidate,
    merge_person_duplicate_candidate,
    refresh_person_duplicate_candidates,
    reject_person_duplicate_candidate,
)


router = APIRouter(prefix="/authors", tags=["authors"], dependencies=[Depends(get_current_active_user)])


class DuplicateCandidateRow(BaseModel):
    id: int
    id_personal_a: int | None = None
    id_personal_b: int | None = None
    nombre_a: str
    nombre_b: str
    score: float
    reason: str
    status: str
    total_contributions_a: int
    total_contributions_b: int


class MergeDuplicateRequest(BaseModel):
    keep_person_id: int


class RejectDuplicateRequest(BaseModel):
    note: str | None = None


def _candidate_rows(cur: psycopg.Cursor) -> list[DuplicateCandidateRow]:
    return [DuplicateCandidateRow(**dict(row)) for row in cur.fetchall()]


@router.get("/duplicates", response_model=list[DuplicateCandidateRow])
def list_duplicate_candidates(
    conn: psycopg.Connection = Depends(get_connection),
) -> list[DuplicateCandidateRow]:
    # El frontend necesita contexto extra para decidir fusiones, por eso aqui
    # se acompana cada candidato con el volumen de contribuciones de cada autor.
    cur = conn.execute(
        """
        WITH person_activity AS (
          SELECT
            pi.id,
            (
              COALESCE(pub.publications, 0) +
              COALESCE(proj.projects, 0) +
              COALESCE(rep.reports, 0) +
              COALESCE(prop.properties, 0) +
              COALESCE(aw.awards, 0) +
              COALESCE(th.theses, 0)
            )::INTEGER AS total_contributions
          FROM core.personal_investigacion pi
          LEFT JOIN (
            SELECT id_personal, COUNT(*)::INTEGER AS publications
            FROM core.personal_publicacion
            GROUP BY id_personal
          ) pub ON pub.id_personal = pi.id
          LEFT JOIN (
            SELECT id_personal, COUNT(*)::INTEGER AS projects
            FROM core.personal_proyecto
            GROUP BY id_personal
          ) proj ON proj.id_personal = pi.id
          LEFT JOIN (
            SELECT id_personal, COUNT(*)::INTEGER AS reports
            FROM core.personal_informe
            GROUP BY id_personal
          ) rep ON rep.id_personal = pi.id
          LEFT JOIN (
            SELECT id_personal, COUNT(*)::INTEGER AS properties
            FROM core.personal_propiedad
            GROUP BY id_personal
          ) prop ON prop.id_personal = pi.id
          LEFT JOIN (
            SELECT id_personal, COUNT(*)::INTEGER AS awards
            FROM core.personal_premio
            GROUP BY id_personal
          ) aw ON aw.id_personal = pi.id
          LEFT JOIN (
            SELECT id_personal, COUNT(*)::INTEGER AS theses
            FROM core.personal_proyecto_fin_estudios
            GROUP BY id_personal
          ) th ON th.id_personal = pi.id
        )
        SELECT
          c.id,
          c.id_personal_a,
          c.id_personal_b,
          c.nombre_a,
          c.nombre_b,
          c.score::FLOAT8 AS score,
          c.reason,
          c.status,
          COALESCE(pa.total_contributions, 0)::INTEGER AS total_contributions_a,
          COALESCE(pb.total_contributions, 0)::INTEGER AS total_contributions_b
        FROM core.personal_duplicate_candidate c
        LEFT JOIN person_activity pa ON pa.id = c.id_personal_a
        LEFT JOIN person_activity pb ON pb.id = c.id_personal_b
        WHERE status = 'pending'
        ORDER BY score DESC, c.id ASC
        """
    )
    return _candidate_rows(cur)


@router.post("/duplicates/recompute", response_model=list[DuplicateCandidateRow])
def recompute_duplicate_candidates(
    conn: psycopg.Connection = Depends(get_connection),
) -> list[DuplicateCandidateRow]:
    # Reutiliza la logica del ETL para recomputar candidatos sin reimportar datos.
    refresh_person_duplicate_candidates(conn)
    cur = conn.execute(
        """
        WITH person_activity AS (
          SELECT
            pi.id,
            (
              COALESCE(pub.publications, 0) +
              COALESCE(proj.projects, 0) +
              COALESCE(rep.reports, 0) +
              COALESCE(prop.properties, 0) +
              COALESCE(aw.awards, 0) +
              COALESCE(th.theses, 0)
            )::INTEGER AS total_contributions
          FROM core.personal_investigacion pi
          LEFT JOIN (
            SELECT id_personal, COUNT(*)::INTEGER AS publications
            FROM core.personal_publicacion
            GROUP BY id_personal
          ) pub ON pub.id_personal = pi.id
          LEFT JOIN (
            SELECT id_personal, COUNT(*)::INTEGER AS projects
            FROM core.personal_proyecto
            GROUP BY id_personal
          ) proj ON proj.id_personal = pi.id
          LEFT JOIN (
            SELECT id_personal, COUNT(*)::INTEGER AS reports
            FROM core.personal_informe
            GROUP BY id_personal
          ) rep ON rep.id_personal = pi.id
          LEFT JOIN (
            SELECT id_personal, COUNT(*)::INTEGER AS properties
            FROM core.personal_propiedad
            GROUP BY id_personal
          ) prop ON prop.id_personal = pi.id
          LEFT JOIN (
            SELECT id_personal, COUNT(*)::INTEGER AS awards
            FROM core.personal_premio
            GROUP BY id_personal
          ) aw ON aw.id_personal = pi.id
          LEFT JOIN (
            SELECT id_personal, COUNT(*)::INTEGER AS theses
            FROM core.personal_proyecto_fin_estudios
            GROUP BY id_personal
          ) th ON th.id_personal = pi.id
        )
        SELECT
          c.id,
          c.id_personal_a,
          c.id_personal_b,
          c.nombre_a,
          c.nombre_b,
          c.score::FLOAT8 AS score,
          c.reason,
          c.status,
          COALESCE(pa.total_contributions, 0)::INTEGER AS total_contributions_a,
          COALESCE(pb.total_contributions, 0)::INTEGER AS total_contributions_b
        FROM core.personal_duplicate_candidate c
        LEFT JOIN person_activity pa ON pa.id = c.id_personal_a
        LEFT JOIN person_activity pb ON pb.id = c.id_personal_b
        WHERE status = 'pending'
        ORDER BY score DESC, c.id ASC
        """
    )
    return _candidate_rows(cur)


@router.post("/duplicates/{candidate_id}/merge")
def merge_duplicate_candidate(
    candidate_id: int,
    payload: MergeDuplicateRequest,
    conn: psycopg.Connection = Depends(get_connection),
) -> dict[str, str]:
    # La fusion real vive en load_core.loader porque debe mover relaciones
    # entre tablas puente y aliases de forma coherente.
    try:
        merge_person_duplicate_candidate(conn, candidate_id, payload.keep_person_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"status": "ok"}


@router.post("/duplicates/{candidate_id}/reject")
def reject_duplicate_candidate(
    candidate_id: int,
    payload: RejectDuplicateRequest,
    conn: psycopg.Connection = Depends(get_connection),
) -> dict[str, str]:
    # Rechazar no borra el candidato: lo marca como resuelto para trazabilidad.
    try:
        reject_person_duplicate_candidate(conn, candidate_id)
        if payload.note:
            conn.execute(
                """
                UPDATE core.personal_duplicate_candidate
                SET resolution_note = %s
                WHERE id = %s
                """,
                (payload.note.strip(), candidate_id),
            )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"status": "ok"}


@router.post("/duplicates/{candidate_id}/keep")
def keep_identity_candidate(
    candidate_id: int,
    conn: psycopg.Connection = Depends(get_connection),
) -> dict[str, str]:
    # Caso especial para nombres incompletos: se conservan como validos.
    try:
        keep_manual_identity_candidate(conn, candidate_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"status": "ok"}


@router.post("/duplicates/{candidate_id}/discard")
def discard_identity_candidate(
    candidate_id: int,
    conn: psycopg.Connection = Depends(get_connection),
) -> dict[str, str]:
    # Caso especial para nombres incompletos: se descartan del catalogo de personas.
    try:
        discard_manual_identity_candidate(conn, candidate_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"status": "ok"}
