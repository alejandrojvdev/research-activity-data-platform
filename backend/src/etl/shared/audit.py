"""Persistencia de metadatos de carga en stg.load_audit."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Optional

import psycopg
from psycopg.rows import dict_row

from etl.config import settings


def compute_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_hash_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def ensure_audit_table(conn) -> None:
    # La auditoria vive en staging porque describe cargas, no entidades de negocio.
    conn.execute(
        """
        CREATE SCHEMA IF NOT EXISTS stg;
        CREATE TABLE IF NOT EXISTS stg.load_audit (
            id BIGSERIAL PRIMARY KEY,
            filename TEXT NOT NULL,
            filesize BIGINT NOT NULL,
            filehash TEXT NOT NULL,
            loaded_at TIMESTAMP NOT NULL DEFAULT NOW(),
            status TEXT NOT NULL DEFAULT 'pending',
            message TEXT,
            source_user TEXT
        );
        """
    )


def register_load(path: Path, source_user: Optional[str] = None) -> int:
    """Inserta registro en stg.load_audit y devuelve id."""
    path = Path(path)
    size = path.stat().st_size
    filehash = compute_hash(path)
    return register_virtual_load(path.name, size, filehash, source_user=source_user)


def register_virtual_load(
    filename: str,
    filesize: int,
    filehash: str,
    source_user: Optional[str] = None,
) -> int:
    """Inserta una carga logica no asociada a un fichero fisico."""
    with psycopg.connect(settings.db_dsn, row_factory=dict_row, autocommit=True) as conn:
        ensure_audit_table(conn)
        cur = conn.execute(
            """
            INSERT INTO stg.load_audit (filename, filesize, filehash, source_user)
            VALUES (%s, %s, %s, %s)
            RETURNING id
            """,
            (filename, filesize, filehash, source_user),
        )
        return cur.fetchone()["id"]


def update_status(load_id: int, status: str, message: str | None = None) -> None:
    # El estado final se actualiza una sola vez por carga para que frontend y
    # operaciones puedan reconstruir que ha ocurrido.
    with psycopg.connect(settings.db_dsn, row_factory=dict_row, autocommit=True) as conn:
        conn.execute(
            "UPDATE stg.load_audit SET status=%s, message=%s WHERE id=%s",
            (status, message, load_id),
        )
