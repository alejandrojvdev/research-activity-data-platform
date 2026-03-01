"""Validaciones de negocio para el paso stg -> core."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import re
import unicodedata
from typing import Callable

import pandas as pd


CURRENT_YEAR = date.today().year
MAX_YEAR = CURRENT_YEAR + 1
DOI_PATTERN = re.compile(r"^10\.\S+/\S+$", re.IGNORECASE)


@dataclass
class ValidationIssue:
    sheet: str
    row: int
    column: str
    message: str


def _norm(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", str(text))
    without_accents = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    return without_accents.strip().lower().replace("_", " ")


def _find_col(df: pd.DataFrame, aliases: list[str]) -> str | None:
    wanted = {_norm(alias) for alias in aliases}
    for col in df.columns:
        if _norm(col) in wanted:
            return col
    return None


def _is_empty(value: object) -> bool:
    return str(value).strip() == ""


def _add_required_issues(
    issues: list[ValidationIssue],
    df: pd.DataFrame,
    sheet: str,
    label: str,
    aliases: list[str],
) -> str | None:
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
        if allow_zero:
            valid = value >= 0
            rule = ">= 0"
        else:
            valid = value > 0
            rule = "> 0"
        if not valid:
            issues.append(ValidationIssue(sheet, int(idx) + 2, col, f"Valor fuera de rango ({rule})"))


def _add_date_order_issues(
    issues: list[ValidationIssue],
    df: pd.DataFrame,
    sheet: str,
    start_aliases: list[str],
    end_aliases: list[str],
) -> None:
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
            issues.append(ValidationIssue(sheet, int(idx) + 2, f"{start_col}/{end_col}", "Fecha invalida"))
            continue
        if end_dt < start_dt:
            issues.append(ValidationIssue(sheet, int(idx) + 2, end_col, "Fecha fin/defensa anterior a fecha inicio/publicacion"))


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
    col = _find_col(df, aliases)
    if col is None:
        return
    series = df[col].astype(str).str.strip()
    mask = (series != "") & series.duplicated(keep=False)
    for idx in df[mask].index:
        issues.append(ValidationIssue(sheet, int(idx) + 2, label, "Valor duplicado dentro de la hoja"))


def _validate_publicaciones(df: pd.DataFrame, issues: list[ValidationIssue]) -> None:
    sheet = "PUBLICACIONES"
    _add_required_issues(issues, df, sheet, "Titulo", ["titulo", "titulo publicacion"])
    _add_required_issues(issues, df, sheet, "Tipo publicacion", ["tipo publicacion", "tipo"])
    _add_required_issues(issues, df, sheet, "Anio", ["anio", "ano"])
    _add_year_issues(issues, df, sheet, ["anio", "ano"])
    _add_positive_number_issues(issues, df, sheet, ["num paginas", "numero paginas", "paginas"], allow_zero=False)
    _add_non_empty_if_present_issues(issues, df, sheet, ["nipo", "isbn", "doi"])
    _add_duplicate_issues(issues, df, sheet, ["doi"], "DOI")

    doi_col = _find_col(df, ["doi"])
    if doi_col is not None:
        for idx, raw in df[doi_col].items():
            text = str(raw).strip()
            if text and not DOI_PATTERN.match(text):
                issues.append(ValidationIssue(sheet, int(idx) + 2, doi_col, "Formato DOI invalido"))


def _validate_proyectos(df: pd.DataFrame, issues: list[ValidationIssue]) -> None:
    sheet = "PROYECTOS_INVESTIGACION"
    _add_required_issues(issues, df, sheet, "Codigo", ["codigo"])
    _add_required_issues(issues, df, sheet, "Titulo proyecto", ["titulo proyecto", "titulo"])
    _add_required_issues(issues, df, sheet, "Fecha inicio", ["fecha inicio"])
    _add_positive_number_issues(issues, df, sheet, ["financiacion", "financiamiento"], allow_zero=True)
    _add_date_order_issues(issues, df, sheet, ["fecha inicio"], ["fecha fin"])
    _add_duplicate_issues(issues, df, sheet, ["codigo"], "CODIGO")


def _validate_informes(df: pd.DataFrame, issues: list[ValidationIssue]) -> None:
    sheet = "INFORMES"
    _add_required_issues(issues, df, sheet, "Titulo informe", ["titulo informe", "titulo"])
    _add_required_issues(issues, df, sheet, "Anio", ["anio", "ano"])
    _add_year_issues(issues, df, sheet, ["anio", "ano"])


def _validate_propiedad(df: pd.DataFrame, issues: list[ValidationIssue]) -> None:
    sheet = "PROPIEDAD_INDUSTRIAL"
    _add_required_issues(issues, df, sheet, "Nombre", ["nombre"])
    _add_non_empty_if_present_issues(issues, df, sheet, ["num registro", "numero registro", "num solicitud", "numero solicitud"])
    _add_duplicate_issues(issues, df, sheet, ["num registro", "numero registro"], "NUM_REGISTRO")
    _add_duplicate_issues(issues, df, sheet, ["num solicitud", "numero solicitud"], "NUM_SOLICITUD")
    _add_date_order_issues(issues, df, sheet, ["fecha solicitud"], ["fecha concesion"])


def _validate_premios(df: pd.DataFrame, issues: list[ValidationIssue]) -> None:
    sheet = "PREMIOS"
    _add_required_issues(issues, df, sheet, "Titulo", ["titulo"])
    _add_required_issues(issues, df, sheet, "Anio", ["anio", "ano"])
    _add_required_issues(issues, df, sheet, "Tipo premio", ["tipo premio"])
    _add_year_issues(issues, df, sheet, ["anio", "ano"])


def _validate_pfe(df: pd.DataFrame, issues: list[ValidationIssue]) -> None:
    sheet = "PROYECTOS_FIN_ESTUDIOS"
    _add_required_issues(issues, df, sheet, "Titulo", ["titulo"])
    _add_required_issues(issues, df, sheet, "Tipo proyecto", ["tipo proyecto"])
    _add_required_issues(issues, df, sheet, "Autor", ["autor"])
    _add_date_order_issues(issues, df, sheet, ["fecha publicacion"], ["fecha defensa"])


def _validate_formacion(df: pd.DataFrame, issues: list[ValidationIssue]) -> None:
    sheet = "ACTIVIDADES_FORMACION"
    _add_required_issues(issues, df, sheet, "Titulo", ["titulo"])
    _add_required_issues(issues, df, sheet, "Fecha inicio", ["fecha inicio"])
    _add_required_issues(issues, df, sheet, "Tipo formacion", ["tipo formacion"])
    _add_positive_number_issues(issues, df, sheet, ["horas"], allow_zero=False)
    _add_date_order_issues(issues, df, sheet, ["fecha inicio"], ["fecha fin"])


def _validate_divulgacion(df: pd.DataFrame, issues: list[ValidationIssue]) -> None:
    sheet = "ACTIVIDADES_DIVULGACION"
    _add_required_issues(issues, df, sheet, "Titulo actividad", ["titulo actividad", "titulo"])
    _add_required_issues(issues, df, sheet, "Fecha celebracion", ["fecha celebracion"])
    _add_required_issues(issues, df, sheet, "Tipo actividad", ["tipo actividad"])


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
