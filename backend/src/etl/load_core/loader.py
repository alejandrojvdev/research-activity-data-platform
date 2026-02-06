"""Carga hacia el esquema core (placeholder)."""
from __future__ import annotations

from typing import Dict
import pandas as pd


def load_core(dataframes: Dict[str, pd.DataFrame]) -> None:
    """
    Inserta datos ya validados en las tablas core.
    TODO: Implementar mapeos hoja->tabla y claves foráneas según el modelo E/R.
    """
    # Aquí se implementará la lógica de inserción en core usando sentencias INSERT/ON CONFLICT.
    raise NotImplementedError("Pendiente de implementar mapeo y carga al esquema core.")
