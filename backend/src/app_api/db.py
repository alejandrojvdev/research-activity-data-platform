"""Acceso compartido a PostgreSQL para la API."""
from __future__ import annotations

from collections.abc import Iterator

import psycopg
from psycopg.rows import dict_row

from etl.config import settings
from etl.load_core.loader import refresh_person_duplicate_candidates


def get_connection() -> Iterator[psycopg.Connection]:
    conn = psycopg.connect(settings.db_dsn, row_factory=dict_row, autocommit=True)
    try:
        yield conn
    finally:
        conn.close()


def ensure_dashboard_indexes() -> None:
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

        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_personal_publicacion_id_personal
            ON core.personal_publicacion (id_personal)
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_personal_informe_id_personal
            ON core.personal_informe (id_personal)
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_personal_proyecto_id_personal
            ON core.personal_proyecto (id_personal)
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_personal_propiedad_id_personal
            ON core.personal_propiedad (id_personal)
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_personal_premio_id_personal
            ON core.personal_premio (id_personal)
            """
        )
        refresh_person_duplicate_candidates(conn)
