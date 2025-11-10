import argparse
import os
import datetime as dt
import io

import pandas as pd
import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv

# 1) cargar variables de .env
load_dotenv()
DB_DSN = (
    f"postgresql://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}"
    f"@localhost:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}"
)

def normalize_col(colname: str) -> str:
    out = colname.strip().lower()
    rep = {"á":"a","é":"e","í":"i","ó":"o","ú":"u","ü":"u","ñ":"n",
           " ":"_","/":"_","-":"_","(":"",")":"","?":""}
    for k,v in rep.items():
        out = out.replace(k,v)
    return out

def ensure_table(conn, schema: str, table: str, cols: list[str]):
    # crea tabla si no existe, y añade columnas TEXT si faltan
    conn.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
    conn.execute(f'''
      CREATE TABLE IF NOT EXISTS "{schema}"."{table}" (
        id BIGSERIAL PRIMARY KEY,
        carga_timestamp TIMESTAMP NOT NULL,
        origen_archivo TEXT NOT NULL,
        origen_hoja TEXT NOT NULL
      )
    ''')

    # con row_factory=dict_row, cada fila es un dict:
    cur = conn.execute("""
      SELECT column_name FROM information_schema.columns
      WHERE table_schema = %s AND table_name = %s
    """, (schema, table))
    existing = {r["column_name"] for r in cur.fetchall()}

    for c in cols:
        if c not in existing:
            conn.execute(f'ALTER TABLE "{schema}"."{table}" ADD COLUMN "{c}" TEXT')

def load_sheet(filepath: str, sheet: str, dest: str):
    # leer excel
    df = pd.read_excel(filepath, sheet_name=sheet, dtype=str).fillna("")
    df.columns = [normalize_col(c) for c in df.columns]

    # separar esquema.tabla
    if "." not in dest:
        raise SystemExit('Usa esquema.tabla, por ejemplo: stg.investigacion_raw')
    schema, table = dest.split(".", 1)

    with psycopg.connect(DB_DSN, row_factory=dict_row, autocommit=True) as conn:
        # asegurar tabla y columnas
        ensure_table(conn, schema, table, list(df.columns))

        # preparar dataframe con metadatos
        dfc = df.copy()
        dfc.insert(0, "origen_hoja", sheet)
        dfc.insert(0, "origen_archivo", os.path.basename(filepath))
        dfc.insert(0, "carga_timestamp", dt.datetime.utcnow().isoformat(sep=" ", timespec="seconds"))

        # ordenar columnas según la tabla
        cur = conn.execute("""
          SELECT column_name FROM information_schema.columns
          WHERE table_schema=%s AND table_name=%s
          ORDER BY ordinal_position
        """, (schema, table))
        cols = [r["column_name"] for r in cur.fetchall() if r["column_name"] != "id"]

        for c in cols:
            if c not in dfc.columns:
                dfc[c] = ""
        dfc = dfc[cols]

        # Genera la lista de columnas ya entrecomilladas
        cols_quoted = ",".join([f'"{c}"' for c in cols])

        # CSV en memoria (texto)
        csv_buf = dfc.to_csv(index=False, header=False)

        # COPY con context manager de psycopg3
        with conn.cursor() as cur:
            with cur.copy(f'COPY "{schema}"."{table}" ({cols_quoted}) FROM STDIN WITH CSV') as cp:
                cp.write(csv_buf)

    print(f"✅ Cargadas {len(df)} filas en {dest}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True, help="Ruta al Excel")
    ap.add_argument("--sheet", required=True, help="Nombre de la hoja en el Excel")
    ap.add_argument("--table", required=True, help="Destino esquema.tabla, ej: stg.investigacion_raw")
    args = ap.parse_args()
    load_sheet(args.file, args.sheet, args.table)

if __name__ == "__main__":
    main()
