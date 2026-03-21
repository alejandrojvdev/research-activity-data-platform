"""Carga de datos validados al esquema core."""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re
import unicodedata
from typing import Any

import pandas as pd
import psycopg
from psycopg.rows import dict_row

from etl.config import settings


CURRENT_YEAR = date.today().year
MAX_YEAR = CURRENT_YEAR + 1


@dataclass
class LoadSummary:
    inserted_rows: int
    per_sheet: dict[str, int]


def _norm(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", str(text))
    without_accents = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    cleaned = re.sub(r"[^a-zA-Z0-9]+", " ", without_accents.strip().lower().replace("_", " "))
    return re.sub(r"\s+", " ", cleaned).strip()


def _find_col(df: pd.DataFrame, aliases: list[str]) -> str | None:
    wanted = {_norm(alias) for alias in aliases}
    for col in df.columns:
        if _norm(col) in wanted:
            return col
    return None


def _is_empty(value: Any) -> bool:
    if value is None:
        return True
    text = str(value).strip()
    if text == "":
        return True
    return text.lower() in {"nan", "none", "nat"}


def _value(row: pd.Series, col: str | None) -> str:
    if col is None:
        return ""
    raw = row.get(col, "")
    if _is_empty(raw):
        return ""
    # Normaliza textos de entrada para evitar variantes triviales en core.
    return re.sub(r"[.\s]+$", "", str(raw).strip())


def _parse_year(raw: str) -> int | None:
    if not raw:
        return None
    try:
        year = int(float(raw.replace(",", ".").strip()))
    except ValueError:
        return None
    if year < 1900 or year > MAX_YEAR:
        return None
    return year


def _parse_date(raw: str) -> date | None:
    if not raw:
        return None
    parsed = pd.to_datetime(raw, errors="coerce")
    if pd.isna(parsed):
        return None
    return parsed.date()


def _parse_decimal(raw: str) -> Decimal | None:
    if not raw:
        return None
    text = raw.replace(",", ".").strip()
    try:
        return Decimal(text)
    except InvalidOperation:
        return None


def _parse_positive_int(raw: str) -> int | None:
    if not raw:
        return None
    value = raw.strip()
    if "-" in value:
        parts = [p.strip() for p in value.split("-")]
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            start = int(parts[0])
            end = int(parts[1])
            if end >= start:
                return (end - start) + 1
    if not value.isdigit():
        return None
    parsed = int(value)
    if parsed <= 0:
        return None
    return parsed


def _split_people(raw: str) -> list[str]:
    text = raw.replace("\n", ",").replace(";", ",").strip()
    if not text:
        return []
    chunks = text.split(",")
    result: list[str] = []
    for chunk in chunks:
        name = chunk.strip(" ,;")
        if name:
            result.append(_canonical_person_name(name))
    return result


def _canonical_person_name(nombre: str) -> str:
    return re.sub(r"\s+", " ", nombre.strip()).upper()


def _person_key(nombre: str) -> str:
    normalized = unicodedata.normalize("NFKD", _canonical_person_name(nombre))
    without_accents = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    return without_accents


def _build_person_cache(conn) -> dict[str, int]:
    cache: dict[str, int] = {}
    cur = conn.execute("SELECT id, nombre FROM core.personal_investigacion")
    for row in cur.fetchall():
        key = _person_key(str(row["nombre"]))
        person_id = int(row["id"])
        if key not in cache or person_id < cache[key]:
            cache[key] = person_id
    return cache


def _merge_existing_personal_duplicates(conn) -> None:
    cur = conn.execute("SELECT id, nombre FROM core.personal_investigacion ORDER BY id")
    by_key: dict[str, list[int]] = {}
    for row in cur.fetchall():
        key = _person_key(str(row["nombre"]))
        by_key.setdefault(key, []).append(int(row["id"]))

    duplicate_groups = [ids for ids in by_key.values() if len(ids) > 1]
    if not duplicate_groups:
        return

    bridges = [
        ("core.personal_publicacion", "id_publicacion"),
        ("core.personal_informe", "id_informe"),
        ("core.personal_proyecto", "codigo_proyecto"),
        ("core.personal_propiedad", "id_propiedad"),
        ("core.personal_premio", "id_premio"),
    ]

    for ids in duplicate_groups:
        canonical_id = min(ids)
        for dup_id in ids:
            if dup_id == canonical_id:
                continue

            for table_name, owner_col in bridges:
                conn.execute(
                    f"""
                    INSERT INTO {table_name} ({owner_col}, id_personal)
                    SELECT {owner_col}, %s
                    FROM {table_name}
                    WHERE id_personal = %s
                    ON CONFLICT DO NOTHING
                    """,
                    (canonical_id, dup_id),
                )
                conn.execute(
                    f"DELETE FROM {table_name} WHERE id_personal = %s",
                    (dup_id,),
                )
            conn.execute("DELETE FROM core.personal_investigacion WHERE id = %s", (dup_id,))


def _ensure_personal_unique_constraint(conn) -> None:
    conn.execute(
        """
        DO $$
        BEGIN
          IF NOT EXISTS (
            SELECT 1
            FROM pg_constraint
            WHERE conname = 'uq_personal_investigacion_nombre'
          ) THEN
            ALTER TABLE core.personal_investigacion
            ADD CONSTRAINT uq_personal_investigacion_nombre UNIQUE (nombre);
          END IF;
        END $$;
        """
    )
    conn.execute(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS uq_personal_investigacion_nombre_canonico
        ON core.personal_investigacion (
          UPPER(TRANSLATE(nombre, 'ÁÉÍÓÚÜÑáéíóúüñ', 'AEIOUUNAEIOUUN'))
        )
        """
    )


def _get_or_create_personal(conn, cache: dict[str, int], nombre: str) -> int:
    canonical_name = _canonical_person_name(nombre)
    key = _person_key(canonical_name)
    if not key:
        raise ValueError("Nombre de personal vacio tras normalizacion.")
    if key in cache:
        return cache[key]

    cur = conn.execute(
        "SELECT id FROM core.personal_investigacion WHERE nombre = %s ORDER BY id LIMIT 1",
        (canonical_name,),
    )
    row = cur.fetchone()
    if row:
        cache[key] = int(row["id"])
        return cache[key]

    cur = conn.execute(
        "INSERT INTO core.personal_investigacion (nombre) VALUES (%s) RETURNING id",
        (canonical_name,),
    )
    person_id = int(cur.fetchone()["id"])
    cache[key] = person_id
    return person_id


def _get_or_create_editorial(conn, cache: dict[str, int], nombre: str) -> int:
    key = nombre.strip()
    if key in cache:
        return cache[key]
    cur = conn.execute(
        """
        INSERT INTO core.editorial (nombre)
        VALUES (%s)
        ON CONFLICT (nombre) DO UPDATE SET nombre = EXCLUDED.nombre
        RETURNING id
        """,
        (key,),
    )
    editorial_id = int(cur.fetchone()["id"])
    cache[key] = editorial_id
    return editorial_id


def _insert_publicaciones(conn, df: pd.DataFrame, person_cache: dict[str, int], editorial_cache: dict[str, int]) -> int:
    if df.empty:
        return 0
    inserted = 0
    c_titulo = _find_col(df, ["titulo_publicacion*", "titulo publicacion", "titulo"])
    c_tipo = _find_col(df, ["tipo_publicacion*", "tipo publicacion", "tipo"])
    c_anio = _find_col(df, ["anio", "ano"])
    c_editorial = _find_col(df, ["editorial"])
    c_revista = _find_col(df, ["revista_referencia", "revista referencia"])
    c_descripcion = _find_col(df, ["descripcion"])
    c_num_paginas = _find_col(df, ["num_paginas", "num paginas", "numero paginas", "paginas"])
    c_prop = _find_col(df, ["propiedad_intelectual"])
    c_nipo = _find_col(df, ["nipo"])
    c_isbn = _find_col(df, ["isbn"])
    c_doi = _find_col(df, ["doi"])
    c_autores = _find_col(df, ["autores"])

    for _, row in df.iterrows():
        titulo = _value(row, c_titulo)
        tipo = _value(row, c_tipo)
        if not titulo or not tipo:
            continue

        editorial_id = None
        editorial_nombre = _value(row, c_editorial)
        if editorial_nombre:
            editorial_id = _get_or_create_editorial(conn, editorial_cache, editorial_nombre)

        cur = conn.execute(
            """
            INSERT INTO core.publicacion (
                titulo_publicacion, tipo_publicacion, anio, editorial_id, revista_referencia, descripcion,
                num_paginas, propiedad_intelectual, nipo, isbn, doi
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                titulo,
                tipo,
                _parse_year(_value(row, c_anio)),
                editorial_id,
                _value(row, c_revista) or None,
                _value(row, c_descripcion) or None,
                _parse_positive_int(_value(row, c_num_paginas)),
                _value(row, c_prop) or None,
                _value(row, c_nipo) or None,
                _value(row, c_isbn) or None,
                _value(row, c_doi) or None,
            ),
        )
        pub_id = int(cur.fetchone()["id"])
        inserted += 1

        for nombre in _split_people(_value(row, c_autores)):
            person_id = _get_or_create_personal(conn, person_cache, nombre)
            conn.execute(
                """
                INSERT INTO core.personal_publicacion (id_publicacion, id_personal)
                VALUES (%s, %s)
                ON CONFLICT DO NOTHING
                """,
                (pub_id, person_id),
            )
    return inserted


def _insert_proyectos(conn, df: pd.DataFrame, person_cache: dict[str, int]) -> int:
    if df.empty:
        return 0
    inserted = 0
    c_codigo = _find_col(df, ["codigo_proyecto*", "codigo_proyecto", "codigo proyecto", "codigo"])
    c_titulo = _find_col(df, ["titulo_proyecto*", "titulo_proyecto", "titulo proyecto", "titulo"])
    c_fecha_inicio = _find_col(df, ["fecha_inicio*", "fecha inicio"])
    c_fecha_fin = _find_col(df, ["fecha_fin", "fecha fin"])
    c_financiacion = _find_col(df, ["financiacion", "financiamiento"])
    c_entidad = _find_col(df, ["entidad_financiadora", "entidad financiadora"])
    c_comentarios = _find_col(df, ["comentarios"])
    c_personal = _find_col(df, ["investigadores_principales", "investigadores principales", "autores"])

    for _, row in df.iterrows():
        codigo = _value(row, c_codigo)
        titulo = _value(row, c_titulo)
        fecha_inicio = _parse_date(_value(row, c_fecha_inicio))
        fecha_fin = _parse_date(_value(row, c_fecha_fin))
        if not codigo or not titulo or fecha_inicio is None:
            continue
        if fecha_fin is not None and fecha_fin < fecha_inicio:
            continue

        conn.execute(
            """
            INSERT INTO core.proyecto (
                codigo, titulo_proyecto, entidad_financiadora, fecha_inicio, fecha_fin, financiacion, comentarios
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (codigo) DO UPDATE SET
                titulo_proyecto = EXCLUDED.titulo_proyecto,
                entidad_financiadora = EXCLUDED.entidad_financiadora,
                fecha_inicio = EXCLUDED.fecha_inicio,
                fecha_fin = EXCLUDED.fecha_fin,
                financiacion = EXCLUDED.financiacion,
                comentarios = EXCLUDED.comentarios
            """,
            (
                codigo,
                titulo,
                _value(row, c_entidad) or None,
                fecha_inicio,
                fecha_fin,
                _parse_decimal(_value(row, c_financiacion)),
                _value(row, c_comentarios) or None,
            ),
        )
        inserted += 1

        for nombre in _split_people(_value(row, c_personal)):
            person_id = _get_or_create_personal(conn, person_cache, nombre)
            conn.execute(
                """
                INSERT INTO core.personal_proyecto (codigo_proyecto, id_personal)
                VALUES (%s, %s)
                ON CONFLICT DO NOTHING
                """,
                (codigo, person_id),
            )
    return inserted


def _find_existing_propiedad(conn, num_registro: str, num_solicitud: str, nombre: str, tipo: str) -> int | None:
    if num_registro:
        cur = conn.execute(
            "SELECT id FROM core.propiedad_intelectual_software WHERE num_registro = %s",
            (num_registro,),
        )
        row = cur.fetchone()
        if row:
            return int(row["id"])
    if num_solicitud:
        cur = conn.execute(
            "SELECT id FROM core.propiedad_intelectual_software WHERE num_solicitud = %s",
            (num_solicitud,),
        )
        row = cur.fetchone()
        if row:
            return int(row["id"])
    cur = conn.execute(
        """
        SELECT id FROM core.propiedad_intelectual_software
        WHERE nombre = %s AND tipo = %s
        ORDER BY id
        LIMIT 1
        """,
        (nombre, tipo),
    )
    row = cur.fetchone()
    if row:
        return int(row["id"])
    return None


def _insert_propiedad(conn, df: pd.DataFrame, person_cache: dict[str, int]) -> int:
    if df.empty:
        return 0
    inserted = 0
    c_tipo = _find_col(df, ["tipo_registro*", "tipo registro", "tipo"])
    c_nombre = _find_col(df, ["nombre*", "nombre"])
    c_fecha_con = _find_col(df, ["fecha_concesion", "fecha concesion"])
    c_ambito = _find_col(df, ["ambito"])
    c_descripcion = _find_col(df, ["descripcion"])
    c_empresas = _find_col(df, ["empresas_explotadoras", "empresas explotadoras"])
    c_entidades = _find_col(df, ["entidades_titulares", "entidades titulares"])
    c_num_reg = _find_col(df, ["num_registro", "numero registro", "num registro"])
    c_num_sol = _find_col(df, ["num_solicitud", "numero solicitud", "num solicitud"])
    c_fecha_sol = _find_col(df, ["fecha_solicitud", "fecha solicitud"])
    c_pais = _find_col(df, ["pais"])
    c_personal = _find_col(df, ["personal involucrado", "personal_involucrado"])
    c_marca = _find_col(df, ["marca_nacional", "marca nacional"])

    for _, row in df.iterrows():
        tipo = _value(row, c_tipo)
        nombre = _value(row, c_nombre)
        if not tipo or not nombre:
            continue
        fecha_con = _parse_date(_value(row, c_fecha_con))
        fecha_sol = _parse_date(_value(row, c_fecha_sol))
        if fecha_con is not None and fecha_sol is not None and fecha_con < fecha_sol:
            continue

        num_reg = _value(row, c_num_reg) or ""
        num_sol = _value(row, c_num_sol) or ""
        propiedad_id = _find_existing_propiedad(conn, num_reg, num_sol, nombre, tipo)
        if propiedad_id is None:
            cur = conn.execute(
                """
                INSERT INTO core.propiedad_intelectual_software (
                    tipo, nombre, fecha_concesion, ambito, descripcion, empresas_explotadoras, entidades_titulares,
                    num_registro, num_solicitud, fecha_solicitud, pais
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    tipo,
                    nombre,
                    fecha_con,
                    _value(row, c_ambito) or None,
                    _value(row, c_descripcion) or None,
                    _value(row, c_empresas) or None,
                    _value(row, c_entidades) or None,
                    num_reg or None,
                    num_sol or None,
                    fecha_sol,
                    _value(row, c_pais) or None,
                ),
            )
            propiedad_id = int(cur.fetchone()["id"])
            inserted += 1

        for personal in _split_people(_value(row, c_personal)):
            person_id = _get_or_create_personal(conn, person_cache, personal)
            conn.execute(
                """
                INSERT INTO core.personal_propiedad (id_personal, id_propiedad)
                VALUES (%s, %s)
                ON CONFLICT DO NOTHING
                """,
                (person_id, propiedad_id),
            )

        marca_nacional = _value(row, c_marca)
        if marca_nacional or "marca" in tipo.lower():
            conn.execute(
                """
                INSERT INTO core.registro_marca (fecha, tipo, nombre, marca_nacional)
                VALUES (%s, %s, %s, %s)
                """,
                (fecha_con, tipo, nombre, marca_nacional or None),
            )
    return inserted


def _insert_informes(conn, df: pd.DataFrame, person_cache: dict[str, int]) -> int:
    if df.empty:
        return 0
    inserted = 0
    c_titulo = _find_col(df, ["titulo_informe*", "titulo informe", "titulo"])
    c_anio = _find_col(df, ["anio", "ano"])
    c_fecha = _find_col(df, ["fecha_inicio", "fecha inicio"])
    c_autores = _find_col(df, ["autores"])
    c_descripcion = _find_col(df, ["descripcion"])

    for _, row in df.iterrows():
        titulo = _value(row, c_titulo)
        if not titulo:
            continue
        cur = conn.execute(
            """
            INSERT INTO core.informe (titulo_informe, anio, fecha_inicio, descripcion)
            VALUES (%s, %s, %s, %s)
            RETURNING id
            """,
            (
                titulo,
                _parse_year(_value(row, c_anio)),
                _parse_date(_value(row, c_fecha)),
                _value(row, c_descripcion) or None,
            ),
        )
        informe_id = int(cur.fetchone()["id"])
        inserted += 1
        for nombre in _split_people(_value(row, c_autores)):
            person_id = _get_or_create_personal(conn, person_cache, nombre)
            conn.execute(
                """
                INSERT INTO core.personal_informe (id_informe, id_personal)
                VALUES (%s, %s)
                ON CONFLICT DO NOTHING
                """,
                (informe_id, person_id),
            )
    return inserted


def _insert_premios(conn, df: pd.DataFrame, person_cache: dict[str, int]) -> int:
    if df.empty:
        return 0
    inserted = 0
    c_titulo = _find_col(df, ["titulo_premio*", "titulo premio", "titulo"])
    c_tipo = _find_col(df, ["tipo_premio*", "tipo premio"])
    c_anio = _find_col(df, ["anio", "ano"])
    c_convocatoria = _find_col(df, ["convocatoria"])
    c_categoria = _find_col(df, ["categoria"])
    c_personal = _find_col(df, ["personal involucrado", "personal_involucrado"])

    for _, row in df.iterrows():
        titulo = _value(row, c_titulo)
        tipo = _value(row, c_tipo)
        if not titulo or not tipo:
            continue
        cur = conn.execute(
            """
            INSERT INTO core.premio (titulo, anio, tipo_premio, convocatoria, categoria)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                titulo,
                _parse_year(_value(row, c_anio)),
                tipo,
                _value(row, c_convocatoria) or None,
                _value(row, c_categoria) or None,
            ),
        )
        premio_id = int(cur.fetchone()["id"])
        inserted += 1
        for nombre in _split_people(_value(row, c_personal)):
            person_id = _get_or_create_personal(conn, person_cache, nombre)
            conn.execute(
                """
                INSERT INTO core.personal_premio (id_personal, id_premio)
                VALUES (%s, %s)
                ON CONFLICT DO NOTHING
                """,
                (person_id, premio_id),
            )
    return inserted


def _insert_pfe(conn, df: pd.DataFrame) -> int:
    if df.empty:
        return 0
    inserted = 0
    c_titulo = _find_col(df, ["titulo*", "titulo"])
    c_tipo = _find_col(df, ["tipo_proyecto*", "tipo proyecto"])
    c_autor = _find_col(df, ["autor*", "autor"])
    c_fecha_pub = _find_col(df, ["fecha_publicacion", "fecha publicacion"])
    c_fecha_def = _find_col(df, ["fecha_defensa", "fecha defensa"])
    c_director = _find_col(df, ["director"])
    c_tutor = _find_col(df, ["tutor"])
    c_info = _find_col(df, ["info", "descripcion"])

    for _, row in df.iterrows():
        titulo = _value(row, c_titulo)
        tipo = _value(row, c_tipo)
        autor = _value(row, c_autor)
        if not titulo or not tipo or not autor:
            continue
        fecha_pub = _parse_date(_value(row, c_fecha_pub))
        fecha_def = _parse_date(_value(row, c_fecha_def))
        if fecha_pub is not None and fecha_def is not None and fecha_def < fecha_pub:
            continue
        conn.execute(
            """
            INSERT INTO core.proyecto_fin_estudios (
                titulo, tipo_proyecto, fecha_publicacion, fecha_defensa, autor, tutor, director, descripcion
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                titulo,
                tipo,
                fecha_pub,
                fecha_def,
                autor,
                _value(row, c_tutor) or None,
                _value(row, c_director) or None,
                _value(row, c_info) or None,
            ),
        )
        inserted += 1
    return inserted


def _insert_formacion(conn, df: pd.DataFrame) -> int:
    if df.empty:
        return 0
    inserted = 0
    c_titulo = _find_col(df, ["titulo*", "titulo"])
    c_tipo = _find_col(df, ["tipo_formacion*", "tipo formacion"])
    c_fecha_inicio = _find_col(df, ["fecha_inicio", "fecha inicio"])
    c_fecha_fin = _find_col(df, ["fecha_fin", "fecha fin"])
    c_horas = _find_col(df, ["horas"])
    c_entidad = _find_col(df, ["entidad_acogedora", "entidad acogedora"])
    c_ubicacion = _find_col(df, ["ubicacion"])

    for _, row in df.iterrows():
        titulo = _value(row, c_titulo)
        tipo = _value(row, c_tipo)
        if not titulo or not tipo:
            continue
        fecha_inicio = _parse_date(_value(row, c_fecha_inicio))
        fecha_fin = _parse_date(_value(row, c_fecha_fin))
        if fecha_inicio is not None and fecha_fin is not None and fecha_fin < fecha_inicio:
            continue
        horas = _parse_decimal(_value(row, c_horas))
        if horas is not None and horas <= 0:
            continue
        conn.execute(
            """
            INSERT INTO core.actividad_formacion (
                titulo, fecha_inicio, fecha_fin, horas, tipo_formacion, entidad_acogedora, ubicacion
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                titulo,
                fecha_inicio,
                fecha_fin,
                horas,
                tipo,
                _value(row, c_entidad) or None,
                _value(row, c_ubicacion) or None,
            ),
        )
        inserted += 1
    return inserted


def _insert_divulgacion(conn, df: pd.DataFrame) -> int:
    if df.empty:
        return 0
    inserted = 0
    c_titulo = _find_col(df, ["titulo_actividad*", "titulo actividad", "titulo"])
    c_fecha = _find_col(df, ["fecha_celebracion*", "fecha celebracion"])
    c_tipo = _find_col(df, ["tipo_actividad*", "tipo actividad"])
    c_ambito = _find_col(df, ["ambito_geografico", "ambito geografico"])
    c_entidad = _find_col(df, ["entidad_organizadora", "entidad organizadora"])
    c_observaciones = _find_col(df, ["observaciones"])

    for _, row in df.iterrows():
        titulo = _value(row, c_titulo)
        tipo = _value(row, c_tipo)
        fecha = _parse_date(_value(row, c_fecha))
        if not titulo or not tipo or fecha is None:
            continue
        conn.execute(
            """
            INSERT INTO core.actividad_divulgacion (
                titulo_actividad, fecha_celebracion, tipo_actividad, ambito_geografico, entidad_organizadora,
                observaciones
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                titulo,
                fecha,
                tipo,
                _value(row, c_ambito) or None,
                _value(row, c_entidad) or None,
                _value(row, c_observaciones) or None,
            ),
        )
        inserted += 1
    return inserted


def _sheet_rows(df: pd.DataFrame | None) -> pd.DataFrame:
    if df is None:
        return pd.DataFrame()
    return df.copy()


def _pairs(summary: dict[str, int]) -> Iterable[int]:
    return summary.values()


def _is_core_ready(conn) -> bool:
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
    return bool(row and row["ready"])


def _ensure_core_initialized(conn) -> None:
    if _is_core_ready(conn):
        return

    # backend/src/etl/load_core/loader.py -> app/
    app_dir = Path(__file__).resolve().parents[4]
    init_scripts = [
        app_dir / "db" / "init" / "00_schemas.sql",
        app_dir / "db" / "init" / "01_core.sql",
    ]
    for script in init_scripts:
        if not script.exists():
            raise FileNotFoundError(f"No existe script de inicializacion: {script}")
        sql = script.read_text(encoding="utf-8")
        conn.execute(sql)

    if not _is_core_ready(conn):
        raise RuntimeError("No se pudo inicializar el esquema core.")


def _ensure_core_optional_columns(conn) -> None:
    conn.execute(
        """
        ALTER TABLE core.informe
          ADD COLUMN IF NOT EXISTS descripcion TEXT
        """
    )
    conn.execute(
        """
        ALTER TABLE core.propiedad_intelectual_software
          ADD COLUMN IF NOT EXISTS ambito TEXT
        """
    )
    conn.execute(
        """
        ALTER TABLE core.actividad_divulgacion
          ADD COLUMN IF NOT EXISTS observaciones TEXT
        """
    )


def load_core(dataframes: dict[str, pd.DataFrame]) -> LoadSummary:
    """Carga tablas core a partir de dataframes ya validados/filtrados."""
    editorial_cache: dict[str, int] = {}
    per_sheet: dict[str, int] = {}

    with psycopg.connect(settings.db_dsn, row_factory=dict_row, autocommit=True) as conn:
        _ensure_core_initialized(conn)
        _ensure_core_optional_columns(conn)
        _merge_existing_personal_duplicates(conn)
        _ensure_personal_unique_constraint(conn)
        person_cache = _build_person_cache(conn)
        per_sheet["PUBLICACIONES"] = _insert_publicaciones(
            conn,
            _sheet_rows(dataframes.get("PUBLICACIONES")),
            person_cache,
            editorial_cache,
        )
        per_sheet["PROYECTOS_INVESTIGACION"] = _insert_proyectos(
            conn,
            _sheet_rows(dataframes.get("PROYECTOS_INVESTIGACION")),
            person_cache,
        )
        per_sheet["PROPIEDAD_INDUSTRIAL"] = _insert_propiedad(
            conn,
            _sheet_rows(dataframes.get("PROPIEDAD_INDUSTRIAL")),
            person_cache,
        )
        per_sheet["INFORMES"] = _insert_informes(
            conn,
            _sheet_rows(dataframes.get("INFORMES")),
            person_cache,
        )
        per_sheet["PREMIOS"] = _insert_premios(
            conn,
            _sheet_rows(dataframes.get("PREMIOS")),
            person_cache,
        )
        per_sheet["PROYECTOS_FIN_ESTUDIOS"] = _insert_pfe(
            conn,
            _sheet_rows(dataframes.get("PROYECTOS_FIN_ESTUDIOS")),
        )
        per_sheet["ACTIVIDADES_FORMACION"] = _insert_formacion(
            conn,
            _sheet_rows(dataframes.get("ACTIVIDADES_FORMACION")),
        )
        per_sheet["ACTIVIDADES_DIVULGACION"] = _insert_divulgacion(
            conn,
            _sheet_rows(dataframes.get("ACTIVIDADES_DIVULGACION")),
        )

    return LoadSummary(inserted_rows=sum(_pairs(per_sheet)), per_sheet=per_sheet)
