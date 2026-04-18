"""Lectura de la plantilla Excel hacia dataframes."""
from __future__ import annotations

import pandas as pd
from pathlib import Path
from typing import Dict

SHEET_DOMAINS = {
    "PUBLICACIONES": "publicaciones",
    "PROYECTOS_INVESTIGACION": "proyectos_investigacion",
    "PROPIEDAD_INDUSTRIAL": "propiedad_industrial",
    "INFORMES": "informes",
    "ACTIVIDADES_DIVULGACION": "actividades_divulgacion",
    "ACTIVIDADES_FORMACION": "actividades_formacion",
    "PREMIOS": "premios",
    "PROYECTOS_FIN_ESTUDIOS": "proyectos_fin_estudios",
}


def read_excel(path: str | Path) -> Dict[str, pd.DataFrame]:
    """Carga todas las hojas del Excel en dataframes, preservando el nombre de hoja."""
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(file_path)

    excel = pd.read_excel(file_path, sheet_name=None, dtype=str)
    # Solo nos quedamos con las hojas conocidas, ignoramos instrucciones u otras.
    # El contrato del ETL depende de nombres de hoja concretos.
    dataframes = {
        sheet: df.fillna("").copy()
        for sheet, df in excel.items()
        if sheet in SHEET_DOMAINS
    }
    return dataframes
