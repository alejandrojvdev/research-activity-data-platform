"""Persistencia en el esquema stg.* sin restricciones."""
from __future__ import annotations

import datetime as dt
from typing import Dict

import pandas as pd
import psycopg
from psycopg.rows import dict_row

from etl.config import settings


def normalize_col(colname: str) -> str:
    # Normaliza cabeceras del Excel para crear columnas SQL estables.
    out = colname.strip().lower()
    rep = {"á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u", "ü": "u", "ñ": "n",
           " ": "_", "/": "_", "-": "_", "(": "", ")": "", "?": ""}
    for k, v in rep.items():
        out = out.replace(k, v)
    return out


def ensure_table(conn, schema: str, table: str, columns: list[str]) -> None:
    # Staging es flexible: si aparece una columna nueva en el Excel se anade
    # como TEXT en lugar de rechazar la carga.
    conn.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS "{schema}"."{table}" (
            id BIGSERIAL PRIMARY KEY,
            carga_timestamp TIMESTAMP NOT NULL,
            origen_archivo TEXT NOT NULL,
            origen_hoja TEXT NOT NULL,
            load_audit_id BIGINT
        )
        """
    )
    cur = conn.execute(
        """
        SELECT column_name FROM information_schema.columns
        WHERE table_schema = %s AND table_name = %s
        """,
        (schema, table),
    )
    existing = {r["column_name"] for r in cur.fetchall()}
    for c in columns:
        if c not in existing:
            conn.execute(f'ALTER TABLE "{schema}"."{table}" ADD COLUMN "{c}" TEXT')


def insert_dataframe(
    df: pd.DataFrame,
    dest_schema: str,
    dest_table: str,
    source_file: str,
    source_sheet: str,
    load_audit_id: int | None = None,
) -> int:
    """Inserta un dataframe en la tabla de staging. Devuelve filas insertadas."""
    df = df.copy()
    df.columns = [normalize_col(c) for c in df.columns]

    with psycopg.connect(settings.db_dsn, row_factory=dict_row, autocommit=True) as conn:
        ensure_table(conn, dest_schema, dest_table, list(df.columns))

        df.insert(0, "origen_hoja", source_sheet)
        df.insert(0, "origen_archivo", source_file)
        df.insert(
            0,
            "carga_timestamp",
            dt.datetime.utcnow().isoformat(sep=" ", timespec="seconds"),
        )
        df.insert(0, "load_audit_id", load_audit_id)

        cur = conn.execute(
            """
            SELECT column_name FROM information_schema.columns
            WHERE table_schema=%s AND table_name=%s
            ORDER BY ordinal_position
            """,
            (dest_schema, dest_table),
        )
        cols = [r["column_name"] for r in cur.fetchall() if r["column_name"] != "id"]
        for c in cols:
            if c not in df.columns:
                df[c] = ""
        df = df[cols]

        cols_quoted = ",".join([f'"{c}"' for c in cols])
        # COPY es mucho mas eficiente que insertar fila a fila para cargas amplias.
        csv_buf = df.to_csv(index=False, header=False)
        with conn.cursor() as cur:
            with cur.copy(
                f'COPY "{dest_schema}"."{dest_table}" ({cols_quoted}) FROM STDIN WITH CSV'
            ) as cp:
                cp.write(csv_buf)
    return len(df)


def load_staging(dataframes: Dict[str, pd.DataFrame], source_file: str, load_audit_id: int | None = None) -> None:
    """Persistir todas las hojas en sus tablas stg.<domain>."""
    # El nombre de hoja se usa como nombre de tabla staging para mantener trazabilidad.
    for sheet_name, df in dataframes.items():
        dest_schema = "stg"
        dest_table = sheet_name.lower()
        insert_dataframe(df, dest_schema, dest_table, source_file, sheet_name, load_audit_id)
