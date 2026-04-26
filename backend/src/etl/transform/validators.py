"""Validaciones de negocio para el paso stg -> core."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import unicodedata
from typing import Callable

import pandas as pd
import re

CURRENT_YEAR = date.today().year
MAX_YEAR = CURRENT_YEAR + 1


@dataclass
class ValidationIssue:
    sheet: str
    row: int
    column: str
    message: str


# --- Utilidades genericas para encontrar columnas y detectar valores vacios ---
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


def _is_empty(value: object) -> bool:
    if value is None:
        return True
    text = str(value).strip()
    if text == "":
        return True
    return text.lower() in {"nan", "none", "nat"}


def _add_required_issues(
    issues: list[ValidationIssue],
    df: pd.DataFrame,
    sheet: str,
    label: str,
    aliases: list[str],
) -> str | None:
    # Si falta una columna obligatoria se marca con fila 0 para que la hoja
    # completa quede descartada al cargar en core.
    col = _find_col(df, aliases)
    if col is None:
        issues.append(ValidationIssue(sheet, 0, label, "Columna obligatoria ausente"))
        return None
    empties = df[df[col].map(_is_empty)]
    for idx in empties.index:
        issues.append(ValidationIssue(sheet, int(idx) + 2, col, "Valor obligatorio vacio"))
    return col


def _add_year_issues(
    issues: list[ValidationIssue],
    df: pd.DataFrame,
    sheet: str,
    aliases: list[str],
) -> None:
    col = _find_col(df, aliases)
    if col is None:
        return
    for idx, raw in df[col].items():
        if _is_empty(raw):
            continue
        parsed = pd.to_numeric(str(raw).strip(), errors="coerce")
        if pd.isna(parsed):
            issues.append(ValidationIssue(sheet, int(idx) + 2, col, "Anio invalido"))
            continue
        year = int(parsed)
        if year < 1900 or year > MAX_YEAR:
            issues.append(ValidationIssue(sheet, int(idx) + 2, col, f"Anio fuera de rango (1900-{MAX_YEAR})"))


def _add_positive_number_issues(
    issues: list[ValidationIssue],
    df: pd.DataFrame,
    sheet: str,
    aliases: list[str],
    allow_zero: bool = False,
) -> None:
    col = _find_col(df, aliases)
    if col is None:
        return
    for idx, raw in df[col].items():
        if _is_empty(raw):
            continue
        text = str(raw).strip().replace(",", ".")
        parsed = pd.to_numeric(text, errors="coerce")
        if pd.isna(parsed):
            issues.append(ValidationIssue(sheet, int(idx) + 2, col, "Valor numerico invalido"))
            continue
        value = float(parsed)
        if value < 0:
            issues.append(ValidationIssue(sheet, int(idx) + 2, col, "Valor no puede ser negativo"))
            continue
        if allow_zero:
            valid = value >= 0
            rule = ">= 0"
        else:
            valid = value > 0
            rule = "> 0"
        if not valid:
            issues.append(ValidationIssue(sheet, int(idx) + 2, col, f"Valor fuera de rango ({rule})"))


def _add_positive_integer_issues(
    issues: list[ValidationIssue],
    df: pd.DataFrame,
    sheet: str,
    aliases: list[str],
    allow_range: bool = False,
) -> None:
    col = _find_col(df, aliases)
    if col is None:
        return
    for idx, raw in df[col].items():
        if _is_empty(raw):
            continue
        text = str(raw).strip().replace("\u2013", "-").replace("\u2014", "-")
        if text.startswith("-"):
            issues.append(ValidationIssue(sheet, int(idx) + 2, col, "Valor no puede ser negativo"))
            continue
        if allow_range and "-" in text:
            parts = [part.strip() for part in text.split("-")]
            if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                start = int(parts[0])
                end = int(parts[1])
                if start > 0 and end >= start:
                    continue
            issues.append(ValidationIssue(sheet, int(idx) + 2, col, "Rango numerico invalido"))
            continue
        if not text.isdigit():
            issues.append(ValidationIssue(sheet, int(idx) + 2, col, "Valor entero invalido"))
            continue
        if int(text) <= 0:
            issues.append(ValidationIssue(sheet, int(idx) + 2, col, "Valor fuera de rango (> 0)"))


def _add_date_order_issues(
    issues: list[ValidationIssue],
    df: pd.DataFrame,
    sheet: str,
    start_aliases: list[str],
    end_aliases: list[str],
    start_label: str | None = None,
    end_label: str | None = None,
) -> None:
    # La validacion de orden solo se aplica cuando ambas fechas son parseables.
    start_col = _find_col(df, start_aliases)
    end_col = _find_col(df, end_aliases)
    if start_col is None or end_col is None:
        return

    for idx, _ in df.iterrows():
        start_val = df.at[idx, start_col]
        end_val = df.at[idx, end_col]
        if _is_empty(start_val) or _is_empty(end_val):
            continue
        start_dt = pd.to_datetime(start_val, errors="coerce")
        end_dt = pd.to_datetime(end_val, errors="coerce")
        if pd.isna(start_dt) or pd.isna(end_dt):
            continue
        if end_dt < start_dt:
            label_start = start_label or start_col.replace("_", " ").strip().lower()
            label_end = end_label or end_col.replace("_", " ").strip().lower()
            issues.append(
                ValidationIssue(
                    sheet,
                    int(idx) + 2,
                    end_col,
                    f"Fecha {label_end} anterior a fecha {label_start}",
                )
            )


def _add_date_parse_issues(
    issues: list[ValidationIssue],
    df: pd.DataFrame,
    sheet: str,
    aliases: list[str],
) -> None:
    col = _find_col(df, aliases)
    if col is None:
        return
    for idx, raw in df[col].items():
        if _is_empty(raw):
            continue
        parsed = pd.to_datetime(raw, errors="coerce")
        if pd.isna(parsed):
            issues.append(ValidationIssue(sheet, int(idx) + 2, col, "Fecha invalida"))


def _add_non_empty_if_present_issues(
    issues: list[ValidationIssue],
    df: pd.DataFrame,
    sheet: str,
    aliases: list[str],
) -> None:
    col = _find_col(df, aliases)
    if col is None:
        return
    for idx, raw in df[col].items():
        # Solo marca valores con espacios en blanco, no nulos reales.
        if str(raw) != "" and _is_empty(raw):
            issues.append(ValidationIssue(sheet, int(idx) + 2, col, "Valor no puede ser solo espacios"))


def _add_duplicate_issues(
    issues: list[ValidationIssue],
    df: pd.DataFrame,
    sheet: str,
    aliases: list[str],
    label: str,
) -> None:
    # Solo detecta duplicados dentro de la hoja actual, no contra datos ya en core.
    col = _find_col(df, aliases)
    if col is None:
        return
    series = df[col].astype(str).str.strip()
    mask = (series != "") & series.duplicated(keep=False)
    for idx in df[mask].index:
        issues.append(ValidationIssue(sheet, int(idx) + 2, label, "Valor duplicado dentro de la hoja"))


def _validate_publicaciones(df: pd.DataFrame, issues: list[ValidationIssue]) -> None:
    sheet = "PUBLICACIONES"
    _add_required_issues(issues, df, sheet, "Titulo", ["titulo", "titulo publicacion", "titulo_publicacion*"])
    _add_required_issues(issues, df, sheet, "Tipo publicacion", ["tipo publicacion", "tipo", "tipo_publicacion*"])
    _add_year_issues(issues, df, sheet, ["anio", "ano"])
    _add_positive_integer_issues(issues, df, sheet, ["num paginas", "numero paginas", "num_paginas", "paginas"], allow_range=True)
    _add_non_empty_if_present_issues(issues, df, sheet, ["nipo", "isbn", "doi"])


def _validate_proyectos(df: pd.DataFrame, issues: list[ValidationIssue]) -> None:
    sheet = "PROYECTOS_INVESTIGACION"
    _add_required_issues(issues, df, sheet, "Codigo", ["codigo", "codigo proyecto", "codigo_proyecto*"])
    _add_required_issues(issues, df, sheet, "Titulo proyecto", ["titulo proyecto", "titulo", "titulo_proyecto*"])
    _add_required_issues(issues, df, sheet, "Fecha inicio", ["fecha inicio", "fecha_inicio*"])
    _add_date_parse_issues(issues, df, sheet, ["fecha inicio", "fecha_inicio*"])
    _add_date_parse_issues(issues, df, sheet, ["fecha fin", "fecha_fin"])
    _add_positive_number_issues(issues, df, sheet, ["financiacion", "financiamiento"], allow_zero=True)
    _add_date_order_issues(
        issues,
        df,
        sheet,
        ["fecha inicio"],
        ["fecha fin"],
        start_label="inicio",
        end_label="fin",
    )
    _add_duplicate_issues(issues, df, sheet, ["codigo", "codigo proyecto", "codigo_proyecto*"], "CODIGO")


def _validate_informes(df: pd.DataFrame, issues: list[ValidationIssue]) -> None:
    sheet = "INFORMES"
    _add_required_issues(issues, df, sheet, "Titulo informe", ["titulo informe", "titulo", "titulo_informe*"])
    _add_year_issues(issues, df, sheet, ["anio", "ano"])


def _validate_propiedad(df: pd.DataFrame, issues: list[ValidationIssue]) -> None:
    sheet = "PROPIEDAD_INDUSTRIAL"
    _add_required_issues(issues, df, sheet, "Tipo", ["tipo", "tipo registro", "tipo_registro*"])
    _add_required_issues(issues, df, sheet, "Nombre", ["nombre", "nombre*"])
    _add_non_empty_if_present_issues(issues, df, sheet, ["num registro", "numero registro", "num solicitud", "numero solicitud"])
    _add_duplicate_issues(issues, df, sheet, ["num registro", "numero registro"], "NUM_REGISTRO")
    _add_duplicate_issues(issues, df, sheet, ["num solicitud", "numero solicitud"], "NUM_SOLICITUD")
    _add_date_order_issues(
        issues,
        df,
        sheet,
        ["fecha solicitud"],
        ["fecha concesion"],
        start_label="solicitud",
        end_label="concesión",
    )


def _validate_premios(df: pd.DataFrame, issues: list[ValidationIssue]) -> None:
    sheet = "PREMIOS"
    _add_required_issues(issues, df, sheet, "Titulo", ["titulo", "titulo premio", "titulo_premio*"])
    _add_required_issues(issues, df, sheet, "Tipo premio", ["tipo premio", "tipo_premio*"])
    _add_year_issues(issues, df, sheet, ["anio", "ano"])


def _validate_pfe(df: pd.DataFrame, issues: list[ValidationIssue]) -> None:
    sheet = "PROYECTOS_FIN_ESTUDIOS"
    _add_required_issues(issues, df, sheet, "Titulo", ["titulo", "titulo*"])
    _add_required_issues(issues, df, sheet, "Tipo proyecto", ["tipo proyecto", "tipo_proyecto*"])
    _add_required_issues(issues, df, sheet, "Autor", ["autor", "autor*"])
    _add_date_order_issues(
        issues,
        df,
        sheet,
        ["fecha publicacion"],
        ["fecha defensa"],
        start_label="publicación",
        end_label="defensa",
    )


def _validate_formacion(df: pd.DataFrame, issues: list[ValidationIssue]) -> None:
    sheet = "ACTIVIDADES_FORMACION"
    _add_required_issues(issues, df, sheet, "Titulo", ["titulo", "titulo*"])
    _add_required_issues(issues, df, sheet, "Tipo formacion", ["tipo formacion", "tipo_formacion*"])
    _add_positive_number_issues(issues, df, sheet, ["horas"], allow_zero=False)
    _add_date_order_issues(
        issues,
        df,
        sheet,
        ["fecha inicio"],
        ["fecha fin"],
        start_label="inicio",
        end_label="fin",
    )


def _validate_divulgacion(df: pd.DataFrame, issues: list[ValidationIssue]) -> None:
    sheet = "ACTIVIDADES_DIVULGACION"
    _add_required_issues(issues, df, sheet, "Titulo actividad", ["titulo actividad", "titulo", "titulo_actividad*"])
    _add_required_issues(issues, df, sheet, "Fecha celebracion", ["fecha celebracion", "fecha_celebracion*"])
    _add_date_parse_issues(issues, df, sheet, ["fecha celebracion", "fecha_celebracion*"])
    _add_required_issues(issues, df, sheet, "Tipo actividad", ["tipo actividad", "tipo_actividad*"])


VALIDATORS: dict[str, Callable[[pd.DataFrame, list[ValidationIssue]], None]] = {
    "PUBLICACIONES": _validate_publicaciones,
    "PROYECTOS_INVESTIGACION": _validate_proyectos,
    "PROPIEDAD_INDUSTRIAL": _validate_propiedad,
    "INFORMES": _validate_informes,
    "ACTIVIDADES_DIVULGACION": _validate_divulgacion,
    "ACTIVIDADES_FORMACION": _validate_formacion,
    "PREMIOS": _validate_premios,
    "PROYECTOS_FIN_ESTUDIOS": _validate_pfe,
}


def validate(df_map: dict[str, pd.DataFrame]) -> list[ValidationIssue]:
    """Ejecuta validaciones por hoja segun reglas de negocio core."""
    issues: list[ValidationIssue] = []
    for sheet, df in df_map.items():
        validator = VALIDATORS.get(sheet)
        if validator is None:
            continue
        validator(df, issues)
    return issues


def filter_valid_rows(df_map: dict[str, pd.DataFrame]) -> tuple[dict[str, pd.DataFrame], list[ValidationIssue]]:
    """
    Ejecuta validaciones y elimina filas invalidas por hoja.
    Regla: si falta una columna obligatoria (fila=0), se descarta la hoja completa para core.
    """
    issues = validate(df_map)
    rejected_by_sheet: dict[str, set[int]] = {}
    drop_all_sheet: set[str] = set()

    for issue in issues:
        if issue.row == 0:
            drop_all_sheet.add(issue.sheet)
            continue
        if issue.row >= 2:
            rejected_by_sheet.setdefault(issue.sheet, set()).add(issue.row - 2)

    filtered: dict[str, pd.DataFrame] = {}
    for sheet, df in df_map.items():
        if sheet in drop_all_sheet:
            # Se mantiene la hoja vacia para que el resumen del upload siga
            # reflejando su existencia aunque no inserte nada en core.
            filtered[sheet] = df.iloc[0:0].copy()
            continue
        rejected = rejected_by_sheet.get(sheet, set())
        if not rejected:
            filtered[sheet] = df.copy()
            continue
        keep_mask = [idx not in rejected for idx in df.index]
        filtered[sheet] = df.loc[keep_mask].copy()

    return filtered, issues
