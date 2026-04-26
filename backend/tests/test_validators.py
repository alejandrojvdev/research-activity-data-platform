from __future__ import annotations

import pandas as pd

from etl.transform.validators import validate


def _messages_for(df_map: dict[str, pd.DataFrame], column: str) -> list[str]:
    return [issue.message for issue in validate(df_map) if issue.column == column]


def test_publication_pages_reject_negative_values_and_accept_page_ranges():
    issues = validate(
        {
            "PUBLICACIONES": pd.DataFrame(
                [
                    {
                        "titulo_publicacion*": "Publicacion negativa",
                        "tipo_publicacion*": "Articulo",
                        "num_paginas": "-3",
                    },
                    {
                        "titulo_publicacion*": "Publicacion con rango",
                        "tipo_publicacion*": "Articulo",
                        "num_paginas": "12-15",
                    },
                ]
            )
        }
    )

    page_issues = [issue for issue in issues if issue.column == "num_paginas"]
    assert len(page_issues) == 1
    assert page_issues[0].row == 2
    assert page_issues[0].message == "Valor no puede ser negativo"


def test_project_funding_rejects_negative_values_but_accepts_zero():
    messages = _messages_for(
        {
            "PROYECTOS_INVESTIGACION": pd.DataFrame(
                [
                    {
                        "codigo_proyecto*": "P-1",
                        "titulo_proyecto*": "Proyecto negativo",
                        "fecha_inicio*": "2024-01-01",
                        "financiacion": "-1",
                    },
                    {
                        "codigo_proyecto*": "P-2",
                        "titulo_proyecto*": "Proyecto cero",
                        "fecha_inicio*": "2024-01-01",
                        "financiacion": "0",
                    },
                ]
            )
        },
        "financiacion",
    )

    assert messages == ["Valor no puede ser negativo"]


def test_training_hours_reject_negative_and_zero_values():
    messages = _messages_for(
        {
            "ACTIVIDADES_FORMACION": pd.DataFrame(
                [
                    {"titulo*": "Curso negativo", "tipo_formacion*": "Curso", "horas": "-2"},
                    {"titulo*": "Curso cero", "tipo_formacion*": "Curso", "horas": "0"},
                ]
            )
        },
        "horas",
    )

    assert messages == ["Valor no puede ser negativo", "Valor fuera de rango (> 0)"]


def test_year_fields_reject_negative_values_as_out_of_range():
    messages = _messages_for(
        {
            "INFORMES": pd.DataFrame(
                [{"titulo_informe*": "Informe negativo", "anio": "-2024"}]
            ),
            "PREMIOS": pd.DataFrame(
                [{"tipo_premio*": "Institucional", "titulo_premio*": "Premio negativo", "anio": "-2024"}]
            ),
        },
        "anio",
    )

    assert len(messages) == 2
    assert all(message.startswith("Anio fuera de rango") for message in messages)
