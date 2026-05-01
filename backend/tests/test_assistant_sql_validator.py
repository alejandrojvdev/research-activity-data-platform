from __future__ import annotations

import pytest

from app_api.services.assistant.sql_validator import SQLValidationError, validate_select_sql


ALLOWED_TABLES = {
    "core.publicacion",
    "core.personal_publicacion",
    "core.personal_investigacion",
    "core.personal_proyecto",
    "core.proyecto",
    "core.proyecto_fin_estudios",
}


def test_sql_validator_accepts_select_and_adds_limit():
    result = validate_select_sql(
        """
        SELECT pi.nombre, COUNT(*) AS total
        FROM core.personal_publicacion pp
        JOIN core.personal_investigacion pi ON pi.id = pp.id_personal
        GROUP BY pi.nombre
        ORDER BY total DESC
        """,
        allowed_tables=ALLOWED_TABLES,
        default_limit=50,
        max_limit=200,
    )

    assert result.limit == 50
    assert result.sql.strip().endswith("LIMIT 50")
    assert result.referenced_tables == ("core.personal_publicacion", "core.personal_investigacion")


def test_sql_validator_rejects_forbidden_keyword():
    with pytest.raises(SQLValidationError):
        validate_select_sql(
            "DELETE FROM core.publicacion",
            allowed_tables=ALLOWED_TABLES,
            default_limit=50,
            max_limit=200,
        )


def test_sql_validator_rejects_unknown_table():
    with pytest.raises(SQLValidationError):
        validate_select_sql(
            "SELECT * FROM core.actividad_divulgacion LIMIT 10",
            allowed_tables=ALLOWED_TABLES,
            default_limit=50,
            max_limit=200,
        )


def test_sql_validator_accepts_cte_with_multiple_joins():
    result = validate_select_sql(
        """
        WITH contributions AS (
          SELECT
            pi.id,
            pi.nombre,
            COUNT(DISTINCT p.id) AS publicaciones,
            COUNT(DISTINCT pr.codigo) AS proyectos
          FROM core.personal_investigacion pi
          LEFT JOIN core.personal_publicacion pp ON pp.id_personal = pi.id
          LEFT JOIN core.publicacion p ON p.id = pp.id_publicacion
          LEFT JOIN core.personal_proyecto ppr ON ppr.id_personal = pi.id
          LEFT JOIN core.proyecto pr ON pr.codigo = ppr.codigo_proyecto
          GROUP BY pi.id, pi.nombre
        )
        SELECT nombre, publicaciones, proyectos
        FROM contributions
        WHERE publicaciones > 0 AND proyectos > 0
        ORDER BY publicaciones DESC, proyectos DESC
        """,
        allowed_tables=ALLOWED_TABLES,
        default_limit=50,
        max_limit=200,
    )

    assert result.limit == 50
    assert result.referenced_tables == (
        "core.personal_investigacion",
        "core.personal_publicacion",
        "core.publicacion",
        "core.personal_proyecto",
        "core.proyecto",
    )


def test_sql_validator_ignores_extract_from_when_collecting_tables():
    result = validate_select_sql(
        """
        SELECT EXTRACT(YEAR FROM core.proyecto_fin_estudios.fecha_defensa)::INTEGER AS anio,
               COUNT(*) AS total
        FROM core.proyecto_fin_estudios
        WHERE core.proyecto_fin_estudios.fecha_defensa IS NOT NULL
        GROUP BY anio
        ORDER BY total DESC
        LIMIT 1
        """,
        allowed_tables=ALLOWED_TABLES,
        default_limit=50,
        max_limit=200,
    )

    assert result.limit == 1
    assert result.referenced_tables == ("core.proyecto_fin_estudios",)
