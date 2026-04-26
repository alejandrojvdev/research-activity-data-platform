"""Carga de datos validados al esquema core."""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from itertools import combinations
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


# --- Helpers basicos de normalizacion y parseo de valores ---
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


# --- Normalizacion de personas, aliases y heuristicas de deduplicacion ---
def _clean_person_fragment(value: str) -> str:
    text = unicodedata.normalize("NFKC", str(value))
    text = re.sub(r"\bM\s*\.?\s*[ªA]\b", " MARIA ", text, flags=re.IGNORECASE)
    text = re.sub(r"[\u2018\u2019'`]+", "", text)
    text = re.sub(r"[-/]+", " ", text)
    text = re.sub(r"[.]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip(" ,;")


def _person_tokens(nombre: str) -> list[str]:
    tokens = [token for token in _clean_person_fragment(nombre).split(" ") if token]
    # Elimina iniciales o letras sueltas que suelen introducir ruido y duplicados.
    return [token for token in tokens if not (len(token) == 1 and token.isalpha())]


def _requires_manual_identity_review(nombre: str) -> bool:
    return len(_person_tokens(nombre)) <= 1


def _canonical_person_name(nombre: str) -> str:
    return " ".join(_person_tokens(nombre)).upper()


def _person_key(nombre: str) -> str:
    normalized = unicodedata.normalize("NFKD", _canonical_person_name(nombre))
    without_accents = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    cleaned = re.sub(r"[^A-Z0-9]+", " ", without_accents)
    return re.sub(r"\s+", " ", cleaned).strip()


def _levenshtein_distance(left: str, right: str) -> int:
    if left == right:
        return 0
    if not left:
        return len(right)
    if not right:
        return len(left)

    previous = list(range(len(right) + 1))
    for i, left_char in enumerate(left, start=1):
        current = [i]
        for j, right_char in enumerate(right, start=1):
            insert_cost = current[j - 1] + 1
            delete_cost = previous[j] + 1
            replace_cost = previous[j - 1] + (0 if left_char == right_char else 1)
            current.append(min(insert_cost, delete_cost, replace_cost))
        previous = current
    return previous[-1]


def _similarity_ratio(left: str, right: str) -> float:
    longest = max(len(left), len(right))
    if longest == 0:
        return 1.0
    return 1 - (_levenshtein_distance(left, right) / longest)


def _surname_key(nombre: str) -> str:
    return " ".join(_surname_parts(nombre))


def _surname_parts(nombre: str) -> list[str]:
    tokens = _person_key(nombre).split()
    if len(tokens) >= 3:
        return tokens[-2:]
    if len(tokens) >= 2:
        return [tokens[-1]]
    return tokens


def _given_name_key(nombre: str) -> str:
    tokens = _person_key(nombre).split()
    if len(tokens) >= 3:
        return " ".join(tokens[:-2])
    if len(tokens) >= 2:
        return tokens[0]
    return " ".join(tokens)


def _duplicate_candidate_reason(nombre_a: str, nombre_b: str) -> tuple[float, str] | None:
    key_a = _person_key(nombre_a)
    key_b = _person_key(nombre_b)
    if not key_a or not key_b or key_a == key_b:
        return None

    surname_parts_a = _surname_parts(nombre_a)
    surname_parts_b = _surname_parts(nombre_b)
    given_a = _given_name_key(nombre_a)
    given_b = _given_name_key(nombre_b)
    if not given_a or not given_b:
        return None

    if (
        given_a == given_b
        and surname_parts_a
        and surname_parts_b
        and surname_parts_a[0] == surname_parts_b[0]
        and (len(surname_parts_a) == 1 or len(surname_parts_b) == 1)
        and surname_parts_a != surname_parts_b
    ):
        return 0.96, "Mismo nombre y primer apellido; uno de los registros no incluye segundo apellido"

    surname_a = " ".join(surname_parts_a)
    surname_b = " ".join(surname_parts_b)
    if not surname_a or surname_a != surname_b:
        return None

    if given_a in given_b or given_b in given_a:
        return 0.94, "Coincidencia exacta de apellidos y nombre contenido en una variante ampliada"

    similarity = _similarity_ratio(given_a, given_b)
    if similarity >= 0.84:
        return similarity, "Coincidencia exacta de apellidos y alta similitud en el nombre"

    full_similarity = _similarity_ratio(key_a, key_b)
    if full_similarity >= 0.9:
        return full_similarity, "Alta similitud global entre nombres normalizados"

    return None


def _looks_like_inverted_name(left: str, right: str) -> bool:
    left_clean = _clean_person_fragment(left)
    right_clean = _clean_person_fragment(right)
    if not left_clean or not right_clean:
        return False
    left_tokens = left_clean.split()
    right_tokens = right_clean.split()
    if len(left_tokens) > 4 or len(right_tokens) > 4:
        return False
    if len(right_tokens) == 1 and len(right_tokens[0]) == 1:
        return True
    if all(token.isupper() for token in left_tokens):
        return True
    return False


def _split_people_from_chunk(raw: str) -> list[str]:
    text = _clean_person_fragment(raw)
    if not text:
        return []
    chunks = [chunk.strip() for chunk in text.split(",") if chunk.strip()]
    if len(chunks) == 2 and _looks_like_inverted_name(chunks[0], chunks[1]):
        return [_canonical_person_name(f"{chunks[1]} {chunks[0]}")]
    if len(chunks) > 2 and len(chunks) % 2 == 0:
        pairs = [(chunks[index], chunks[index + 1]) for index in range(0, len(chunks), 2)]
        if all(_looks_like_inverted_name(left, right) for left, right in pairs):
            return [_canonical_person_name(f"{right} {left}") for left, right in pairs]
    result: list[str] = []
    for chunk in chunks or [text]:
        name = _canonical_person_name(chunk)
        if name:
            result.append(name)
    return result


def _split_people(raw: str) -> list[str]:
    text = str(raw).replace("\r", "\n").strip()
    if not text:
        return []
    # Usuarios suelen separar autores con "&", "y" o "and" en lugar de comas.
    text = re.sub(r"\s*(?:&|\band\b|\by\b)\s*", ";", text, flags=re.IGNORECASE)
    top_level = [chunk.strip() for chunk in re.split(r"[;\n]+", text) if chunk.strip()]
    if not top_level:
        top_level = [text]

    result: list[str] = []
    for chunk in top_level:
        result.extend(_split_people_from_chunk(chunk))

    seen: set[str] = set()
    deduped: list[str] = []
    for name in result:
        key = _person_key(name)
        if not key or key in seen:
            continue
        seen.add(key)
        deduped.append(name)
    return deduped


def _build_person_cache(conn) -> dict[str, int]:
    # El cache evita consultar la misma persona repetidamente durante una carga.
    cache: dict[str, int] = {}
    cur = conn.execute("SELECT id, nombre FROM core.personal_investigacion")
    for row in cur.fetchall():
        key = _person_key(str(row["nombre"]))
        person_id = int(row["id"])
        if key not in cache or person_id < cache[key]:
            cache[key] = person_id
    cur = conn.execute("SELECT id_personal, alias_normalizado FROM core.personal_alias")
    for row in cur.fetchall():
        key = str(row["alias_normalizado"]).strip()
        if not key:
            continue
        person_id = int(row["id_personal"])
        if key not in cache or person_id < cache[key]:
            cache[key] = person_id
    return cache


def _register_person_alias(conn, person_id: int, alias_original: str) -> None:
    alias_original = str(alias_original).strip()
    alias_normalizado = _person_key(alias_original)
    if not alias_original or not alias_normalizado:
        return
    conn.execute(
        """
        INSERT INTO core.personal_alias (id_personal, alias_original, alias_normalizado)
        VALUES (%s, %s, %s)
        ON CONFLICT (alias_normalizado) DO NOTHING
        """,
        (person_id, alias_original, alias_normalizado),
    )


def _merge_existing_personal_duplicates(conn) -> None:
    # Antes de cargar nuevos datos se consolidan duplicados exactos ya presentes
    # en core para simplificar el catalogo de personas.
    cur = conn.execute("SELECT id, nombre FROM core.personal_investigacion ORDER BY id")
    by_key: dict[str, list[int]] = {}
    for row in cur.fetchall():
        key = _person_key(str(row["nombre"]))
        by_key.setdefault(key, []).append(int(row["id"]))

    duplicate_groups = [ids for ids in by_key.values() if len(ids) > 1]
    if not duplicate_groups:
        return

    for ids in duplicate_groups:
        canonical_id = min(ids)
        for dup_id in ids:
            if dup_id == canonical_id:
                continue
            _merge_person_records(conn, canonical_id, dup_id)


def _ensure_personal_unique_constraint(conn) -> None:
    # Este bloque crea la infraestructura minima para deduplicacion y aliases
    # incluso si la base se inicializo con una version antigua del esquema.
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
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS core.personal_alias (
          id BIGSERIAL PRIMARY KEY,
          id_personal BIGINT NOT NULL REFERENCES core.personal_investigacion(id) ON DELETE CASCADE,
          alias_original TEXT NOT NULL,
          alias_normalizado TEXT NOT NULL,
          created_at TIMESTAMP NOT NULL DEFAULT NOW()
        )
        """
    )
    conn.execute(
        """
        DO $$
        BEGIN
          IF NOT EXISTS (
            SELECT 1
            FROM pg_constraint
            WHERE conname = 'uq_personal_alias_normalizado'
          ) THEN
            ALTER TABLE core.personal_alias
            ADD CONSTRAINT uq_personal_alias_normalizado UNIQUE (alias_normalizado);
          END IF;
        END $$;
        """
    )
    conn.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_personal_alias_id_personal
        ON core.personal_alias (id_personal)
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS core.personal_duplicate_candidate (
          id BIGSERIAL PRIMARY KEY,
          id_personal_a BIGINT REFERENCES core.personal_investigacion(id) ON DELETE SET NULL,
          id_personal_b BIGINT REFERENCES core.personal_investigacion(id) ON DELETE SET NULL,
          nombre_a TEXT NOT NULL,
          nombre_b TEXT NOT NULL,
          key_a TEXT NOT NULL,
          key_b TEXT NOT NULL,
          score NUMERIC(6,4) NOT NULL,
          reason TEXT NOT NULL,
          status TEXT NOT NULL DEFAULT 'pending',
          resolution_note TEXT,
          merged_into BIGINT REFERENCES core.personal_investigacion(id) ON DELETE SET NULL,
          created_at TIMESTAMP NOT NULL DEFAULT NOW(),
          reviewed_at TIMESTAMP,
          CONSTRAINT ck_personal_duplicate_status
            CHECK (status IN ('pending', 'confirmed_merge', 'rejected')),
          CONSTRAINT uq_personal_duplicate_pair UNIQUE (id_personal_a, id_personal_b)
        )
        """
    )
    conn.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_personal_duplicate_status
        ON core.personal_duplicate_candidate (status)
        """
    )


def _get_or_create_personal(conn, cache: dict[str, int], nombre: str) -> int:
    # Toda entidad relacionada con personas pasa por aqui para reutilizar IDs
    # existentes y registrar variantes de nombre como aliases.
    canonical_name = _canonical_person_name(nombre)
    key = _person_key(nombre)
    if not key:
        raise ValueError("Nombre de personal vacio tras normalizacion.")
    if key in cache:
        person_id = cache[key]
        _register_person_alias(conn, person_id, nombre)
        _register_person_alias(conn, person_id, canonical_name)
        return person_id

    cur = conn.execute(
        "SELECT id FROM core.personal_investigacion WHERE nombre = %s ORDER BY id LIMIT 1",
        (canonical_name,),
    )
    row = cur.fetchone()
    if row:
        person_id = int(row["id"])
        cache[key] = person_id
        cache[_person_key(canonical_name)] = person_id
        _register_person_alias(conn, person_id, nombre)
        _register_person_alias(conn, person_id, canonical_name)
        return person_id

    cur = conn.execute(
        "INSERT INTO core.personal_investigacion (nombre) VALUES (%s) RETURNING id",
        (canonical_name,),
    )
    person_id = int(cur.fetchone()["id"])
    cache[key] = person_id
    cache[_person_key(canonical_name)] = person_id
    _register_person_alias(conn, person_id, nombre)
    _register_person_alias(conn, person_id, canonical_name)
    return person_id


def _merge_person_records(conn, canonical_id: int, duplicate_id: int) -> None:
    if canonical_id == duplicate_id:
        return

    # Cada tabla puente se recompone moviendo primero las relaciones y borrando
    # despues las del duplicado, evitando perder enlaces de negocio.
    bridges = [
        ("core.personal_publicacion", "id_publicacion"),
        ("core.personal_informe", "id_informe"),
        ("core.personal_proyecto", "codigo_proyecto"),
        ("core.personal_propiedad", "id_propiedad"),
        ("core.personal_premio", "id_premio"),
        ("core.personal_proyecto_fin_estudios", "id_proyecto_fin_estudios"),
    ]

    for table_name, owner_col in bridges:
        conn.execute(
            f"""
            INSERT INTO {table_name} ({owner_col}, id_personal)
            SELECT {owner_col}, %s
            FROM {table_name}
            WHERE id_personal = %s
            ON CONFLICT DO NOTHING
            """,
            (canonical_id, duplicate_id),
        )
        conn.execute(f"DELETE FROM {table_name} WHERE id_personal = %s", (duplicate_id,))

    conn.execute(
        """
        UPDATE core.personal_alias
        SET id_personal = %s
        WHERE id_personal = %s
          AND alias_normalizado NOT IN (
            SELECT alias_normalizado
            FROM core.personal_alias
            WHERE id_personal = %s
          )
        """,
        (canonical_id, duplicate_id, canonical_id),
    )
    conn.execute("DELETE FROM core.personal_alias WHERE id_personal = %s", (duplicate_id,))
    conn.execute("DELETE FROM core.personal_investigacion WHERE id = %s", (duplicate_id,))


def _delete_person_record(conn, person_id: int) -> None:
    bridges = [
        "core.personal_publicacion",
        "core.personal_informe",
        "core.personal_proyecto",
        "core.personal_propiedad",
        "core.personal_premio",
        "core.personal_proyecto_fin_estudios",
    ]

    for table_name in bridges:
        conn.execute(f"DELETE FROM {table_name} WHERE id_personal = %s", (person_id,))

    conn.execute("DELETE FROM core.personal_alias WHERE id_personal = %s", (person_id,))
    conn.execute("DELETE FROM core.personal_investigacion WHERE id = %s", (person_id,))


def refresh_person_duplicate_candidates(conn) -> int:
    # Los candidatos se recalculan desde cero para que el panel de revision
    # siempre refleje el estado actual del catalogo de personas.
    _ensure_personal_unique_constraint(conn)
    conn.execute("DELETE FROM core.personal_duplicate_candidate WHERE status = 'pending'")

    cur = conn.execute(
        """
        SELECT id, nombre
        FROM core.personal_investigacion
        ORDER BY id ASC
        """
    )
    people = [dict(row) for row in cur.fetchall()]

    inserted = 0
    for person in people:
        person_id = int(person["id"])
        nombre = str(person["nombre"])
        if not _requires_manual_identity_review(nombre):
            continue
        cur = conn.execute(
            """
            INSERT INTO core.personal_duplicate_candidate (
              id_personal_a,
              id_personal_b,
              nombre_a,
              nombre_b,
              key_a,
              key_b,
              score,
              reason
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                person_id,
                None,
                nombre,
                "Identidad incompleta",
                _person_key(nombre),
                "",
                0.7,
                "Autor con un unico nombre y sin apellidos suficientes; requiere revision manual",
            ),
        )
        if cur.fetchone():
            inserted += 1

    # El resto de candidatos compara pares de personas ya consolidadas.
    for left, right in combinations(people, 2):
        left_id = int(left["id"])
        right_id = int(right["id"])
        if left_id > right_id:
            left, right = right, left
            left_id, right_id = right_id, left_id

        reason = _duplicate_candidate_reason(str(left["nombre"]), str(right["nombre"]))
        if reason is None:
            continue

        score, message = reason
        cur = conn.execute(
            """
            INSERT INTO core.personal_duplicate_candidate (
              id_personal_a,
              id_personal_b,
              nombre_a,
              nombre_b,
              key_a,
              key_b,
              score,
              reason
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (id_personal_a, id_personal_b) DO NOTHING
            RETURNING id
            """,
            (
                left_id,
                right_id,
                str(left["nombre"]),
                str(right["nombre"]),
                _person_key(str(left["nombre"])),
                _person_key(str(right["nombre"])),
                round(score, 4),
                message,
            ),
        )
        if cur.fetchone():
            inserted += 1
    return inserted


def merge_person_duplicate_candidate(conn, candidate_id: int, keep_person_id: int) -> None:
    cur = conn.execute(
        """
        SELECT id, id_personal_a, id_personal_b
        FROM core.personal_duplicate_candidate
        WHERE id = %s
        """,
        (candidate_id,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError("El candidato de duplicado no existe.")

    person_a = row["id_personal_a"]
    person_b = row["id_personal_b"]
    if person_a is None or person_b is None:
        raise ValueError("El candidato ya no apunta a dos personas activas.")
    if keep_person_id not in {int(person_a), int(person_b)}:
        raise ValueError("La persona seleccionada para conservar no coincide con el candidato.")

    # Se conserva explicitamente una persona y se absorben relaciones y aliases
    # de la otra para que el frontend tenga control manual del merge.
    duplicate_id = int(person_b) if keep_person_id == int(person_a) else int(person_a)
    _merge_person_records(conn, keep_person_id, duplicate_id)
    conn.execute(
        """
        UPDATE core.personal_duplicate_candidate
        SET status = 'confirmed_merge',
            reviewed_at = NOW(),
            merged_into = %s,
            resolution_note = %s
        WHERE id = %s
        """,
        (keep_person_id, f"Fusion manual confirmada. Eliminado id_personal={duplicate_id}", candidate_id),
    )
    refresh_person_duplicate_candidates(conn)


def reject_person_duplicate_candidate(conn, candidate_id: int) -> None:
    cur = conn.execute(
        """
        UPDATE core.personal_duplicate_candidate
        SET status = 'rejected',
            reviewed_at = NOW(),
            resolution_note = 'Revisión manual: no corresponde fusionar'
        WHERE id = %s
        RETURNING id
        """,
        (candidate_id,),
    )
    if cur.fetchone() is None:
        raise ValueError("El candidato de duplicado no existe.")


def keep_manual_identity_candidate(conn, candidate_id: int) -> None:
    # Para identidades incompletas, "keep" solo marca el candidato como revisado.
    cur = conn.execute(
        """
        UPDATE core.personal_duplicate_candidate
        SET status = 'rejected',
            reviewed_at = NOW(),
            resolution_note = 'Revision manual: se conserva el autor con identidad insuficiente'
        WHERE id = %s
          AND id_personal_b IS NULL
        RETURNING id
        """,
        (candidate_id,),
    )
    if cur.fetchone() is None:
        raise ValueError("El candidato no corresponde a un caso de identidad insuficiente.")


def discard_manual_identity_candidate(conn, candidate_id: int) -> None:
    # Este caso elimina del catalogo una identidad demasiado pobre para
    # conservarse como persona independiente.
    cur = conn.execute(
        """
        SELECT id_personal_a
        FROM core.personal_duplicate_candidate
        WHERE id = %s
          AND id_personal_b IS NULL
        """,
        (candidate_id,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError("El candidato no corresponde a un caso de identidad insuficiente.")

    person_id = row["id_personal_a"]
    conn.execute(
        """
        UPDATE core.personal_duplicate_candidate
        SET status = 'rejected',
            reviewed_at = NOW(),
            resolution_note = 'Revision manual: se descarta el autor con identidad insuficiente'
        WHERE id = %s
        """,
        (candidate_id,),
    )
    if person_id is not None:
        _delete_person_record(conn, int(person_id))
    refresh_person_duplicate_candidates(conn)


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


# --- Busqueda de registros existentes para evitar duplicados en core ---
def _fetch_existing_id(conn, sql: str, params: tuple[Any, ...]) -> int | None:
    cur = conn.execute(sql, params)
    row = cur.fetchone()
    if row:
        return int(row["id"])
    return None


def _find_existing_publicacion(
    conn,
    titulo: str,
    tipo: str,
    anio: int | None,
    editorial_id: int | None,
    revista_referencia: str | None,
    doi: str | None,
    isbn: str | None,
    nipo: str | None,
) -> int | None:
    for field_name, field_value in (("doi", doi), ("isbn", isbn), ("nipo", nipo)):
        if field_value:
            found_id = _fetch_existing_id(
                conn,
                f"SELECT id FROM core.publicacion WHERE {field_name} = %s ORDER BY id LIMIT 1",
                (field_value,),
            )
            if found_id is not None:
                return found_id
    return _fetch_existing_id(
        conn,
        """
        SELECT id
        FROM core.publicacion
        WHERE titulo_publicacion = %s
          AND tipo_publicacion = %s
          AND anio IS NOT DISTINCT FROM %s
          AND editorial_id IS NOT DISTINCT FROM %s
          AND revista_referencia IS NOT DISTINCT FROM %s
        ORDER BY id
        LIMIT 1
        """,
        (titulo, tipo, anio, editorial_id, revista_referencia),
    )


def _find_existing_informe(conn, titulo: str, anio: int | None, fecha_inicio: date | None, descripcion: str | None) -> int | None:
    return _fetch_existing_id(
        conn,
        """
        SELECT id
        FROM core.informe
        WHERE titulo_informe = %s
          AND anio IS NOT DISTINCT FROM %s
          AND fecha_inicio IS NOT DISTINCT FROM %s
          AND descripcion IS NOT DISTINCT FROM %s
        ORDER BY id
        LIMIT 1
        """,
        (titulo, anio, fecha_inicio, descripcion),
    )


def _find_existing_premio(
    conn,
    titulo: str,
    anio: int | None,
    tipo_premio: str,
    convocatoria: str | None,
    categoria: str | None,
) -> int | None:
    return _fetch_existing_id(
        conn,
        """
        SELECT id
        FROM core.premio
        WHERE titulo = %s
          AND anio IS NOT DISTINCT FROM %s
          AND tipo_premio = %s
          AND convocatoria IS NOT DISTINCT FROM %s
          AND categoria IS NOT DISTINCT FROM %s
        ORDER BY id
        LIMIT 1
        """,
        (titulo, anio, tipo_premio, convocatoria, categoria),
    )


def _find_existing_pfe(
    conn,
    titulo: str,
    tipo_proyecto: str,
    fecha_publicacion: date | None,
    fecha_defensa: date | None,
    autor: str,
) -> int | None:
    return _fetch_existing_id(
        conn,
        """
        SELECT id
        FROM core.proyecto_fin_estudios
        WHERE titulo = %s
          AND tipo_proyecto = %s
          AND fecha_publicacion IS NOT DISTINCT FROM %s
          AND fecha_defensa IS NOT DISTINCT FROM %s
          AND autor = %s
        ORDER BY id
        LIMIT 1
        """,
        (titulo, tipo_proyecto, fecha_publicacion, fecha_defensa, autor),
    )


def _upsert_pfe_directors(conn, person_cache: dict[str, int], pfe_id: int, raw_director: str) -> None:
    for nombre in _split_people(raw_director):
        person_id = _get_or_create_personal(conn, person_cache, nombre)
        conn.execute(
            """
            INSERT INTO core.personal_proyecto_fin_estudios (id_proyecto_fin_estudios, id_personal)
            VALUES (%s, %s)
            ON CONFLICT DO NOTHING
            """,
            (pfe_id, person_id),
        )


def _backfill_pfe_directors(conn, person_cache: dict[str, int]) -> None:
    cur = conn.execute(
        """
        SELECT id, director
        FROM core.proyecto_fin_estudios
        WHERE director IS NOT NULL
          AND BTRIM(director) <> ''
        ORDER BY id ASC
        """
    )
    for row in cur.fetchall():
        _upsert_pfe_directors(conn, person_cache, int(row["id"]), str(row["director"]))


def _find_existing_formacion(
    conn,
    titulo: str,
    fecha_inicio: date | None,
    fecha_fin: date | None,
    horas: Decimal | None,
    tipo_formacion: str,
    entidad_acogedora: str | None,
    ubicacion: str | None,
) -> int | None:
    return _fetch_existing_id(
        conn,
        """
        SELECT id
        FROM core.actividad_formacion
        WHERE titulo = %s
          AND fecha_inicio IS NOT DISTINCT FROM %s
          AND fecha_fin IS NOT DISTINCT FROM %s
          AND horas IS NOT DISTINCT FROM %s
          AND tipo_formacion = %s
          AND entidad_acogedora IS NOT DISTINCT FROM %s
          AND ubicacion IS NOT DISTINCT FROM %s
        ORDER BY id
        LIMIT 1
        """,
        (titulo, fecha_inicio, fecha_fin, horas, tipo_formacion, entidad_acogedora, ubicacion),
    )


def _find_existing_divulgacion(
    conn,
    titulo: str,
    fecha: date,
    tipo: str,
    tipo_impacto: str | None,
    ambito_geografico: str | None,
    entidad: str | None,
    observaciones: str | None,
) -> int | None:
    return _fetch_existing_id(
        conn,
        """
        SELECT id
        FROM core.actividad_divulgacion
        WHERE titulo_actividad = %s
          AND fecha_celebracion = %s
          AND tipo_actividad = %s
          AND tipo_impacto IS NOT DISTINCT FROM %s
          AND ambito_geografico IS NOT DISTINCT FROM %s
          AND entidad_organizadora IS NOT DISTINCT FROM %s
          AND observaciones IS NOT DISTINCT FROM %s
        ORDER BY id
        LIMIT 1
        """,
        (titulo, fecha, tipo, tipo_impacto, ambito_geografico, entidad, observaciones),
    )


def _find_existing_registro_marca(
    conn,
    fecha: date | None,
    tipo: str,
    nombre: str,
    marca_nacional: str | None,
) -> int | None:
    return _fetch_existing_id(
        conn,
        """
        SELECT id
        FROM core.registro_marca
        WHERE fecha IS NOT DISTINCT FROM %s
          AND tipo IS NOT DISTINCT FROM %s
          AND nombre = %s
          AND marca_nacional IS NOT DISTINCT FROM %s
        ORDER BY id
        LIMIT 1
        """,
        (fecha, tipo, nombre, marca_nacional),
    )


# --- Insercion por dominio de negocio ---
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
        revista_referencia = _value(row, c_revista) or None
        descripcion = _value(row, c_descripcion) or None
        num_paginas = _parse_positive_int(_value(row, c_num_paginas))
        propiedad_intelectual = _value(row, c_prop) or None
        nipo = _value(row, c_nipo) or None
        isbn = _value(row, c_isbn) or None
        doi = _value(row, c_doi) or None
        anio = _parse_year(_value(row, c_anio))

        pub_id = _find_existing_publicacion(
            conn,
            titulo,
            tipo,
            anio,
            editorial_id,
            revista_referencia,
            doi,
            isbn,
            nipo,
        )

        if pub_id is None:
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
                    anio,
                    editorial_id,
                    revista_referencia,
                    descripcion,
                    num_paginas,
                    propiedad_intelectual,
                    nipo,
                    isbn,
                    doi,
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

        existing_project_id = _fetch_existing_id(
            conn,
            "SELECT 1 AS id FROM core.proyecto WHERE codigo = %s LIMIT 1",
            (codigo,),
        )
        if existing_project_id is None:
            conn.execute(
                """
                INSERT INTO core.proyecto (
                    codigo, titulo_proyecto, entidad_financiadora, fecha_inicio, fecha_fin, financiacion, comentarios
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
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
                    tipo, nombre, fecha_concesion, descripcion, empresas_explotadoras, entidades_titulares,
                    num_registro, num_solicitud, fecha_solicitud, pais
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    tipo,
                    nombre,
                    fecha_con,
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
        # Algunas filas de propiedad generan tambien un registro secundario en
        # registro_marca para explotar ese subdominio por separado.
        if marca_nacional or "marca" in tipo.lower():
            if _find_existing_registro_marca(conn, fecha_con, tipo, nombre, marca_nacional or None) is None:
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
        anio = _parse_year(_value(row, c_anio))
        fecha_inicio = _parse_date(_value(row, c_fecha))
        descripcion = _value(row, c_descripcion) or None
        informe_id = _find_existing_informe(conn, titulo, anio, fecha_inicio, descripcion)
        if informe_id is None:
            cur = conn.execute(
                """
                INSERT INTO core.informe (titulo_informe, anio, fecha_inicio, descripcion)
                VALUES (%s, %s, %s, %s)
                RETURNING id
                """,
                (
                    titulo,
                    anio,
                    fecha_inicio,
                    descripcion,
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
        anio = _parse_year(_value(row, c_anio))
        convocatoria = _value(row, c_convocatoria) or None
        categoria = _value(row, c_categoria) or None
        premio_id = _find_existing_premio(conn, titulo, anio, tipo, convocatoria, categoria)
        if premio_id is None:
            cur = conn.execute(
                """
                INSERT INTO core.premio (titulo, anio, tipo_premio, convocatoria, categoria)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    titulo,
                    anio,
                    tipo,
                    convocatoria,
                    categoria,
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


def _insert_pfe(conn, df: pd.DataFrame, person_cache: dict[str, int]) -> int:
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
        pfe_id = _find_existing_pfe(conn, titulo, tipo, fecha_pub, fecha_def, autor)
        if pfe_id is None:
            cur = conn.execute(
                """
                INSERT INTO core.proyecto_fin_estudios (
                    titulo, tipo_proyecto, fecha_publicacion, fecha_defensa, autor, tutor, director, descripcion
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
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
            pfe_id = int(cur.fetchone()["id"])
            inserted += 1
        _upsert_pfe_directors(conn, person_cache, pfe_id, _value(row, c_director))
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
        entidad = _value(row, c_entidad) or None
        ubicacion = _value(row, c_ubicacion) or None
        if _find_existing_formacion(conn, titulo, fecha_inicio, fecha_fin, horas, tipo, entidad, ubicacion) is None:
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
                    entidad,
                    ubicacion,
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
    c_tipo_impacto = _find_col(df, ["tipo_impacto", "tipo impacto"])
    c_ambito = _find_col(df, ["ambito_geografico", "ambito geografico"])
    if c_tipo_impacto is None:
        # Compatibilidad con ficheros previos a la separacion de columnas.
        c_tipo_impacto = c_ambito
        c_ambito = None
    c_entidad = _find_col(df, ["entidad_organizadora", "entidad organizadora"])
    c_observaciones = _find_col(df, ["observaciones"])

    for _, row in df.iterrows():
        titulo = _value(row, c_titulo)
        tipo = _value(row, c_tipo)
        fecha = _parse_date(_value(row, c_fecha))
        if not titulo or not tipo or fecha is None:
            continue
        tipo_impacto = _value(row, c_tipo_impacto) or None
        ambito_geografico = _value(row, c_ambito) or None
        entidad = _value(row, c_entidad) or None
        observaciones = _value(row, c_observaciones) or None
        if _find_existing_divulgacion(
            conn, titulo, fecha, tipo, tipo_impacto, ambito_geografico, entidad, observaciones
        ) is None:
            conn.execute(
                """
                INSERT INTO core.actividad_divulgacion (
                    titulo_actividad, fecha_celebracion, tipo_actividad, tipo_impacto, ambito_geografico,
                    entidad_organizadora, observaciones
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    titulo,
                    fecha,
                    tipo,
                    tipo_impacto,
                    ambito_geografico,
                    entidad,
                    observaciones,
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
    # La API y el ETL pueden arrancar sobre una BD vacia; en ese caso se
    # ejecutan los scripts SQL de inicializacion antes de insertar datos.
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
    # Ajustes evolutivos del esquema para mantener compatibilidad con datos
    # antiguos sin exigir una migracion formal previa.
    conn.execute(
        """
        ALTER TABLE core.informe
          ADD COLUMN IF NOT EXISTS descripcion TEXT
        """
    )
    conn.execute(
        """
        ALTER TABLE core.propiedad_intelectual_software
          DROP COLUMN IF EXISTS ambito
        """
    )
    conn.execute(
        """
        DO $$
        BEGIN
          IF EXISTS (
            SELECT 1
            FROM information_schema.columns
            WHERE table_schema = 'core'
              AND table_name = 'actividad_divulgacion'
              AND column_name = 'ambito_geografico'
          ) AND NOT EXISTS (
            SELECT 1
            FROM information_schema.columns
            WHERE table_schema = 'core'
              AND table_name = 'actividad_divulgacion'
              AND column_name = 'tipo_impacto'
          ) THEN
            ALTER TABLE core.actividad_divulgacion
              RENAME COLUMN ambito_geografico TO tipo_impacto;
          END IF;
        END
        $$;
        """
    )
    conn.execute(
        """
        ALTER TABLE core.actividad_divulgacion
          ADD COLUMN IF NOT EXISTS tipo_impacto TEXT
        """
    )
    conn.execute(
        """
        ALTER TABLE core.actividad_divulgacion
          ADD COLUMN IF NOT EXISTS ambito_geografico TEXT
        """
    )
    conn.execute(
        """
        ALTER TABLE core.actividad_divulgacion
          ADD COLUMN IF NOT EXISTS observaciones TEXT
        """
    )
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
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS core.personal_proyecto_fin_estudios (
          id_proyecto_fin_estudios BIGINT NOT NULL REFERENCES core.proyecto_fin_estudios(id) ON DELETE CASCADE,
          id_personal BIGINT NOT NULL REFERENCES core.personal_investigacion(id) ON DELETE CASCADE,
          PRIMARY KEY (id_proyecto_fin_estudios, id_personal)
        )
        """
    )
    conn.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_personal_proyecto_fin_estudios_id_personal
        ON core.personal_proyecto_fin_estudios (id_personal)
        """
    )


def load_core(dataframes: dict[str, pd.DataFrame]) -> LoadSummary:
    """Carga tablas core a partir de dataframes ya validados/filtrados."""
    editorial_cache: dict[str, int] = {}
    per_sheet: dict[str, int] = {}

    with psycopg.connect(settings.db_dsn, row_factory=dict_row, autocommit=True) as conn:
        # La orquestacion central prepara el esquema, consolida personas y
        # procesa cada dominio en un orden estable.
        _ensure_core_initialized(conn)
        _ensure_core_optional_columns(conn)
        _ensure_personal_unique_constraint(conn)
        _merge_existing_personal_duplicates(conn)
        person_cache = _build_person_cache(conn)
        _backfill_pfe_directors(conn, person_cache)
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
            person_cache,
        )
        per_sheet["ACTIVIDADES_FORMACION"] = _insert_formacion(
            conn,
            _sheet_rows(dataframes.get("ACTIVIDADES_FORMACION")),
        )
        per_sheet["ACTIVIDADES_DIVULGACION"] = _insert_divulgacion(
            conn,
            _sheet_rows(dataframes.get("ACTIVIDADES_DIVULGACION")),
        )
        refresh_person_duplicate_candidates(conn)

    return LoadSummary(inserted_rows=sum(_pairs(per_sheet)), per_sheet=per_sheet)
