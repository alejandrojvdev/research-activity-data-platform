from __future__ import annotations

import re
from dataclasses import dataclass


FORBIDDEN_PATTERNS = (
    r"--",
    r"/\*",
    r"\*/",
    r"\binsert\b",
    r"\bupdate\b",
    r"\bdelete\b",
    r"\bdrop\b",
    r"\balter\b",
    r"\bcreate\b",
    r"\btruncate\b",
    r"\bcopy\b",
    r"\bgrant\b",
    r"\brevoke\b",
)

CTE_PATTERN = re.compile(r"(?:\bWITH\s+|,\s*)([a-z_][a-z0-9_]*)\s+AS\s*\(", re.IGNORECASE)
TABLE_REF_PATTERN = re.compile(r"\b(?:from|join)\s+([a-z_][a-z0-9_\.]*)", re.IGNORECASE)
EXTRACT_FROM_PATTERN = re.compile(
    r"\bextract\s*\(\s*[a-z_][a-z0-9_]*\s+from\s+[a-z_][a-z0-9_\.]*\s*\)",
    re.IGNORECASE,
)
LIMIT_PATTERN = re.compile(r"\blimit\s+(\d+)\b", re.IGNORECASE)


class SQLValidationError(ValueError):
    pass


@dataclass(frozen=True)
class ValidatedSQL:
    sql: str
    referenced_tables: tuple[str, ...]
    limit: int


def _strip_code_fences(sql: str) -> str:
    cleaned = sql.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-zA-Z]*\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _mask_extract_from_clauses(sql: str) -> str:
    # EXTRACT(YEAR FROM table.column) contiene un FROM que no referencia tablas.
    # Se enmascara conservando la longitud para que el resto de validaciones vea
    # solo los FROM/JOIN estructurales de la consulta.
    return EXTRACT_FROM_PATTERN.sub(lambda match: " " * len(match.group(0)), sql)


def validate_select_sql(
    sql: str,
    *,
    allowed_tables: set[str],
    default_limit: int,
    max_limit: int,
) -> ValidatedSQL:
    # Esta validacion convierte SQL generado por LLM en algo ejecutable y seguro
    # dentro de un subconjunto muy controlado del esquema core.
    cleaned = _strip_code_fences(sql)
    if not cleaned:
        raise SQLValidationError("La consulta generada esta vacia.")

    if ";" in cleaned:
        stripped = cleaned.rstrip(";").strip()
        if ";" in stripped:
            raise SQLValidationError("Solo se permite una sentencia SQL.")
        cleaned = stripped

    lowered = cleaned.lower()
    if any(re.search(pattern, lowered) for pattern in FORBIDDEN_PATTERNS):
        raise SQLValidationError("La consulta incluye instrucciones no permitidas.")

    if not re.match(r"^\s*(select|with)\b", lowered):
        raise SQLValidationError("Solo se permiten consultas SELECT o WITH ... SELECT.")

    table_scan_sql = _mask_extract_from_clauses(cleaned)
    cte_names = {match.group(1).lower() for match in CTE_PATTERN.finditer(table_scan_sql)}
    referenced_tables: list[str] = []
    for match in TABLE_REF_PATTERN.finditer(table_scan_sql):
        raw_name = match.group(1).strip().rstrip(",")
        normalized = raw_name.lower()
        if normalized in cte_names:
            continue
        if not normalized.startswith("core."):
            raise SQLValidationError(
                "La consulta debe referenciar tablas reales del esquema core con nombre cualificado."
            )
        if normalized not in allowed_tables:
            raise SQLValidationError(f"La tabla {normalized} no esta permitida para el asistente.")
        if normalized not in referenced_tables:
            referenced_tables.append(normalized)

    if not referenced_tables:
        raise SQLValidationError("No se detectaron tablas permitidas del esquema core.")

    limit_match = LIMIT_PATTERN.search(cleaned)
    if limit_match:
        limit_value = int(limit_match.group(1))
        if limit_value > max_limit:
            raise SQLValidationError(f"El LIMIT {limit_value} supera el maximo permitido ({max_limit}).")
        final_sql = cleaned
        final_limit = limit_value
    else:
        # Si el modelo no acota resultados, el backend lo hace por defecto.
        final_limit = default_limit
        final_sql = f"{cleaned}\nLIMIT {default_limit}"

    return ValidatedSQL(sql=final_sql, referenced_tables=tuple(referenced_tables), limit=final_limit)
