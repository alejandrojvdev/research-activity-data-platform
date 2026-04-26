from __future__ import annotations

import pytest

from etl.import_schema import build_manual_dataframe, list_import_sheets


def _field(sheet_name: str, column: str) -> dict:
    sheets = list_import_sheets()
    sheet = next(item for item in sheets if item["name"] == sheet_name)
    return next(field for field in sheet["fields"] if field["column"] == column)


def test_manual_schema_exposes_options_for_categorical_fields():
    assert _field("PUBLICACIONES", "tipo_publicacion*")["options"] == (
        "Artículo en revista internacional",
        "Capítulos de libros internacionales",
        "Libro nacional",
    )
    assert _field("PROPIEDAD_INDUSTRIAL", "tipo_registro*")["options"] == (
        "patentes y registros de software",
        "registros de marca",
    )
    assert _field("PROPIEDAD_INDUSTRIAL", "marca_nacional")["options"] == ()
    assert _field("ACTIVIDADES_DIVULGACION", "tipo_impacto")["options"] == ()
    assert _field("ACTIVIDADES_DIVULGACION", "ambito_geografico")["options"] == (
        "nacional",
        "europeo",
        "internacional",
    )
    assert _field("ACTIVIDADES_FORMACION", "tipo_formacion*")["options"] == ("curso", "taller")
    assert _field("PREMIOS", "tipo_premio*")["options"] == ("recibido", "otorgado")
    assert _field("PROYECTOS_FIN_ESTUDIOS", "tipo_proyecto*")["options"] == (
        "Trabajo Fin de Grado (TFG)",
        "Trabajo Fin de Máster (TFM)",
        "Tesis doctoral",
    )


def test_manual_dataframe_rejects_values_outside_categorical_options():
    with pytest.raises(ValueError, match="Valor no soportado"):
        build_manual_dataframe(
            "PUBLICACIONES",
            {
                "titulo_publicacion*": "Publicacion",
                "tipo_publicacion*": "Articulo inventado",
            },
        )


def test_manual_dataframe_accepts_categorical_values_case_insensitively():
    dataframe = build_manual_dataframe(
        "PROPIEDAD_INDUSTRIAL",
        {
            "tipo_registro*": "registros de marca",
            "nombre*": "Marca X",
            "marca_nacional": "SI",
        },
    )

    assert dataframe.iloc[0]["marca_nacional"] == "SI"
