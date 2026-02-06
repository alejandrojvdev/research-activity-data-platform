"""Validaciones de negocio antes de cargar en core (pendiente de implementar)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List
import pandas as pd


@dataclass
class ValidationIssue:
    sheet: str
    row: int
    column: str
    message: str


def validate_required(df: pd.DataFrame, sheet: str, required_cols: List[str]) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    for col in required_cols:
        if col not in df.columns:
            issues.append(ValidationIssue(sheet, 0, col, "Columna ausente"))
            continue
        empties = df[df[col].astype(str).str.strip() == ""]
        for idx in empties.index:
            issues.append(ValidationIssue(sheet, int(idx) + 2, col, "Valor obligatorio vacío"))  # +2 por header y 1-index
    return issues


def validate(df_map: dict[str, pd.DataFrame]) -> list[ValidationIssue]:
    """Hook central para orquestar validaciones (extender según dominio)."""
    issues: list[ValidationIssue] = []
    # Ejemplo: publicacion requiere titulo y año
    if "PUBLICACIONES" in df_map:
        issues += validate_required(df_map["PUBLICACIONES"], "PUBLICACIONES", ["Título", "Año"])
    return issues
