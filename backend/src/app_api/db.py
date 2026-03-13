"""Acceso compartido a PostgreSQL para la API."""
from __future__ import annotations

from collections.abc import Iterator

import psycopg
from psycopg.rows import dict_row

from etl.config import settings


def get_connection() -> Iterator[psycopg.Connection]:
    conn = psycopg.connect(settings.db_dsn, row_factory=dict_row, autocommit=True)
    try:
        yield conn
    finally:
        conn.close()
