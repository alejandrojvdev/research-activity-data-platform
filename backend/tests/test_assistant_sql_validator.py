from __future__ import annotations

import pytest

from app_api.services.assistant.sql_validator import SQLValidationError, validate_select_sql


ALLOWED_TABLES = {
    "core.publicacion",
    "core.personal_publicacion",
    "core.personal_investigacion",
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
            "SELECT * FROM core.proyecto LIMIT 10",
            allowed_tables=ALLOWED_TABLES,
            default_limit=50,
            max_limit=200,
        )
