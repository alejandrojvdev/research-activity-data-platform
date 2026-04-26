"""Metadatos compartidos para importacion Excel y formularios manuales."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import pandas as pd


@dataclass(frozen=True)
class ImportField:
    column: str
    label: str
    required: bool
    input_type: str = "text"
    help_text: str | None = None
    min_value: float | None = None
    options: tuple[str, ...] = ()


@dataclass(frozen=True)
class ImportSheet:
    name: str
    label: str
    description: str
    fields: tuple[ImportField, ...]


IMPORT_SHEETS: tuple[ImportSheet, ...] = (
    ImportSheet(
        name="PUBLICACIONES",
        label="Publicaciones",
        description="Alta manual de publicaciones con los mismos campos de la hoja Excel.",
        fields=(
            ImportField("titulo_publicacion*", "Titulo publicacion", required=True),
            ImportField(
                "tipo_publicacion*",
                "Tipo publicacion",
                required=True,
                options=(
                    "Artículo en revista internacional",
                    "Capítulos de libros internacionales",
                    "Libro nacional",
                ),
            ),
            ImportField("anio", "Anio", required=False, input_type="number", min_value=1900),
            ImportField(
                "autores",
                "Autores",
                required=False,
                input_type="textarea",
                help_text="Puedes separar varios autores con comas, punto y coma, y o and.",
            ),
            ImportField("editorial", "Editorial", required=False),
            ImportField("revista_referencia", "Revista referencia", required=False),
            ImportField("descripcion", "Descripcion", required=False, input_type="textarea"),
            ImportField("num_paginas", "Numero de paginas", required=False, input_type="number", min_value=1),
            ImportField("propiedad_intelectual", "Propiedad intelectual", required=False),
            ImportField("doi", "DOI", required=False),
            ImportField("isbn", "ISBN", required=False),
            ImportField("nipo", "NIPO", required=False),
        ),
    ),
    ImportSheet(
        name="PROYECTOS_INVESTIGACION",
        label="Proyectos de investigacion",
        description="Alta manual de proyectos con la misma estructura de la hoja Excel.",
        fields=(
            ImportField("codigo_proyecto*", "Codigo proyecto", required=True),
            ImportField("titulo_proyecto*", "Titulo proyecto", required=True),
            ImportField("fecha_inicio*", "Fecha inicio", required=True, input_type="date"),
            ImportField("fecha_fin", "Fecha fin", required=False, input_type="date"),
            ImportField(
                "investigadores_principales",
                "Investigadores principales",
                required=False,
                input_type="textarea",
            ),
            ImportField("entidad_financiadora", "Entidad financiadora", required=False),
            ImportField("financiacion", "Financiacion", required=False, input_type="number", min_value=0),
            ImportField("comentarios", "Comentarios", required=False, input_type="textarea"),
        ),
    ),
    ImportSheet(
        name="PROPIEDAD_INDUSTRIAL",
        label="Propiedad industrial",
        description="Alta manual de patentes, software y marcas siguiendo la hoja Excel.",
        fields=(
            ImportField(
                "tipo_registro*",
                "Tipo registro",
                required=True,
                options=("patentes y registros de software", "registros de marca"),
            ),
            ImportField("nombre*", "Nombre", required=True),
            ImportField("fecha_concesion", "Fecha concesion", required=False, input_type="date"),
            ImportField("personal involucrado", "Personal involucrado", required=False, input_type="textarea"),
            ImportField("empresas_explotadoras", "Empresas explotadoras", required=False),
            ImportField("entidades_titulares", "Entidades titulares", required=False),
            ImportField("num_registro", "Numero de registro", required=False),
            ImportField("num_solicitud", "Numero de solicitud", required=False),
            ImportField("fecha_solicitud", "Fecha solicitud", required=False, input_type="date"),
            ImportField("pais", "Pais", required=False),
            ImportField("marca_nacional", "Marca nacional", required=False),
            ImportField("descripcion", "Descripcion", required=False, input_type="textarea"),
        ),
    ),
    ImportSheet(
        name="INFORMES",
        label="Informes",
        description="Alta manual de informes con los campos visibles en la plantilla.",
        fields=(
            ImportField("titulo_informe*", "Titulo informe", required=True),
            ImportField("anio", "Anio", required=False, input_type="number", min_value=1900),
            ImportField("autores", "Autores", required=False, input_type="textarea"),
            ImportField("descripcion", "Descripcion", required=False, input_type="textarea"),
        ),
    ),
    ImportSheet(
        name="ACTIVIDADES_DIVULGACION",
        label="Actividades de divulgacion",
        description="Alta manual de actividades de divulgacion con la estructura del Excel.",
        fields=(
            ImportField("titulo_actividad*", "Titulo actividad", required=True),
            ImportField("fecha_celebracion", "Fecha celebracion", required=True, input_type="date"),
            ImportField(
                "tipo_actividad*",
                "Tipo actividad",
                required=True,
                options=(
                    "Eventos y colaboraciones",
                    "Entrevistas en medios de comunicación",
                    "Ferias y exhibiciones",
                    "Seminarios",
                    "Conferencias impartidas",
                    "Mesas redondas",
                ),
            ),
            ImportField("tipo_impacto", "Tipo impacto", required=False),
            ImportField(
                "ambito_geografico",
                "Ambito geografico",
                required=False,
                options=("nacional", "europeo", "internacional"),
            ),
            ImportField("entidad_organizadora", "Entidad organizadora", required=False),
            ImportField("observaciones", "Observaciones", required=False, input_type="textarea"),
        ),
    ),
    ImportSheet(
        name="ACTIVIDADES_FORMACION",
        label="Actividades de formacion",
        description="Alta manual de actividades de formacion con la estructura del Excel.",
        fields=(
            ImportField("titulo*", "Titulo", required=True),
            ImportField(
                "tipo_formacion*",
                "Tipo formacion",
                required=True,
                options=("curso", "taller"),
            ),
            ImportField("fecha_inicio", "Fecha inicio", required=False, input_type="date"),
            ImportField("fecha_fin", "Fecha fin", required=False, input_type="date"),
            ImportField("horas", "Horas", required=False, input_type="number", min_value=0),
            ImportField("entidad_acogedora", "Entidad acogedora", required=False),
            ImportField("ubicacion", "Ubicacion", required=False),
        ),
    ),
    ImportSheet(
        name="PREMIOS",
        label="Premios",
        description="Alta manual de premios segun la hoja de la plantilla.",
        fields=(
            ImportField(
                "tipo_premio*",
                "Tipo premio",
                required=True,
                options=("recibido", "otorgado"),
            ),
            ImportField("titulo_premio*", "Titulo premio", required=True),
            ImportField("anio", "Anio", required=False, input_type="number", min_value=1900),
            ImportField("convocatoria", "Convocatoria", required=False),
            ImportField("categoria", "Categoria", required=False),
            ImportField("personal involucrado", "Personal involucrado", required=False, input_type="textarea"),
        ),
    ),
    ImportSheet(
        name="PROYECTOS_FIN_ESTUDIOS",
        label="Proyectos fin de estudios",
        description="Alta manual de TFG, TFM u otros proyectos fin de estudios.",
        fields=(
            ImportField("titulo*", "Titulo", required=True),
            ImportField(
                "tipo_proyecto*",
                "Tipo proyecto",
                required=True,
                options=("Trabajo Fin de Grado (TFG)", "Trabajo Fin de Máster (TFM)", "Tesis doctoral"),
            ),
            ImportField("autor*", "Autor", required=True),
            ImportField("fecha_publicacion", "Fecha publicacion", required=False, input_type="date"),
            ImportField("fecha_defensa", "Fecha defensa", required=False, input_type="date"),
            ImportField("director", "Director", required=False),
            ImportField("tutor", "Tutor", required=False),
            ImportField("info", "Informacion adicional", required=False, input_type="textarea"),
        ),
    ),
)


IMPORT_SHEETS_BY_NAME = {sheet.name: sheet for sheet in IMPORT_SHEETS}


def list_import_sheets() -> list[dict[str, Any]]:
    # La API devuelve este payload al frontend para renderizar formularios dinamicos.
    return [asdict(sheet) for sheet in IMPORT_SHEETS]


def get_import_sheet(sheet_name: str) -> ImportSheet | None:
    return IMPORT_SHEETS_BY_NAME.get(sheet_name)


def _matches_option(value: str, options: tuple[str, ...]) -> bool:
    normalized_value = value.strip().casefold()
    return any(normalized_value == option.casefold() for option in options)


def build_manual_dataframe(sheet_name: str, values: dict[str, object]) -> pd.DataFrame:
    # Convierte la entrada manual al mismo formato tabular que espera el ETL.
    sheet = get_import_sheet(sheet_name)
    if sheet is None:
        raise ValueError(f"Hoja no soportada: {sheet_name}")

    normalized_values = dict(values)

    allowed_columns = {field.column for field in sheet.fields}
    unknown_columns = sorted(set(normalized_values) - allowed_columns)
    if unknown_columns:
        raise ValueError(f"Campos no soportados para {sheet_name}: {', '.join(unknown_columns)}")

    row: dict[str, str] = {}
    has_content = False
    for field in sheet.fields:
        raw = normalized_values.get(field.column, "")
        if raw is None:
            text = ""
        else:
            text = str(raw).strip()
        if text and field.options and not _matches_option(text, field.options):
            raise ValueError(f"Valor no soportado para {field.label}: {text}")
        if text:
            has_content = True
        row[field.column] = text

    if not has_content:
        raise ValueError("Debes rellenar al menos un campo del formulario.")

    return pd.DataFrame([row], columns=[field.column for field in sheet.fields])
