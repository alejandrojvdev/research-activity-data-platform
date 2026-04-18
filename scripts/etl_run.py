#!/usr/bin/env python
"""Pipeline rapido: Excel -> stg (y hook para core)."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

# Permite ejecutar el script sin instalar el paquete (añade app/backend/src al path).
APP_DIR = Path(__file__).resolve().parents[1]
BACKEND_SRC = APP_DIR / "backend" / "src"
if str(BACKEND_SRC) not in sys.path:
    sys.path.insert(0, str(BACKEND_SRC))

from etl.extract.excel_reader import read_excel
from etl.load_stg.writer import load_staging
from etl.load_core.loader import load_core
from etl.shared.audit import register_load, update_status
from etl.transform.validators import filter_valid_rows


def main() -> None:
    # Script operativo del ETL completo desde CLI.
    parser = argparse.ArgumentParser(description="Ejecuta el ETL desde un Excel.")
    parser.add_argument("--file", required=True, help="Ruta al Excel de entrada.")
    parser.add_argument(
        "--skip-core",
        action="store_true",
        help="Solo carga en staging; no inserta en core.",
    )
    args = parser.parse_args()

    excel_path = Path(args.file)
    load_id = register_load(excel_path)

    try:
        sheets = read_excel(excel_path)
        load_staging(sheets, source_file=excel_path.name, load_audit_id=load_id)
        if not args.skip_core:
            # Solo las filas validas pasan a core; el resto se informa en auditoria.
            valid_sheets, issues = filter_valid_rows(sheets)
            core_summary = load_core(valid_sheets)
            if issues:
                shown = issues[:20]
                details = "\n".join(
                    f"- [{issue.sheet}] fila {issue.row}, columna '{issue.column}': {issue.message}"
                    for issue in shown
                )
                hidden = len(issues) - len(shown)
                extra = f"\n... y {hidden} incidencia(s) mas." if hidden > 0 else ""
                msg = (
                    "Carga en core finalizada con incidencias. "
                    "Algunos registros no se cargaron por no cumplir informacion obligatoria o reglas de validacion.\n"
                    f"{details}{extra}"
                )
                print(msg)
                update_status(load_id, "done_with_warnings", msg)
            else:
                msg = f"Carga finalizada. Registros insertados en core: {core_summary.inserted_rows}"
                print(msg)
                update_status(load_id, "done", msg)
        else:
            update_status(load_id, "done", "Carga finalizada en staging (core omitido)")
    except Exception as exc:  # noqa: BLE001
        update_status(load_id, "error", str(exc))
        raise


if __name__ == "__main__":
    main()
