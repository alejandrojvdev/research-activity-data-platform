"""Acceso compartido a PostgreSQL para la API."""
from __future__ import annotations

from collections.abc import Iterator

import psycopg
from psycopg.rows import dict_row

from etl.config import settings
from etl.load_core.loader import (
    _backfill_pfe_directors,
    _build_person_cache,
    _ensure_core_optional_columns,
    _ensure_personal_unique_constraint,
    _merge_existing_personal_duplicates,
    refresh_person_duplicate_candidates,
)


def get_connection() -> Iterator[psycopg.Connection]:
    # Dependencia compartida por los routers para trabajar con autocommit y
    # devolver filas como diccionarios.
    conn = psycopg.connect(settings.db_dsn, row_factory=dict_row, autocommit=True)
    try:
        yield conn
    finally:
        conn.close()


def ensure_dashboard_indexes() -> None:
    # Esta rutina protege el arranque cuando la BD aun no tiene inicializado
    # el esquema core y crea indices para consultas frecuentes del dashboard.
    with psycopg.connect(settings.db_dsn, row_factory=dict_row, autocommit=True) as conn:
        cur = conn.execute(
            """
            SELECT EXISTS (
              SELECT 1
              FROM information_schema.tables
              WHERE table_schema = 'core' AND table_name = 'publicacion'
            ) AS ready
            """
        )
        row = cur.fetchone()
        if not row or not row["ready"]:
            return

        _ensure_core_optional_columns(conn)
        _ensure_personal_unique_constraint(conn)
        _merge_existing_personal_duplicates(conn)
        person_cache = _build_person_cache(conn)
        _backfill_pfe_directors(conn, person_cache)
        # Se recalculan candidatos al arrancar para que la revision manual de
        # duplicados siempre parta del estado actual de core.
        refresh_person_duplicate_candidates(conn)
