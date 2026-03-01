#!/usr/bin/env python
"""Pipeline rapido: Excel -> stg (y hook para core)."""
from __future__ import annotations

import argparse
from pathlib import Path

from etl.extract.excel_reader import read_excel
from etl.load_stg.writer import load_staging
from etl.load_core.loader import load_core
from etl.shared.audit import register_load, update_status
from etl.transform.validators import validate


def main() -> None:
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
            issues = validate(sheets)
            if issues:
                shown = issues[:20]
                details = "\n".join(
                    f"- [{issue.sheet}] fila {issue.row}, columna '{issue.column}': {issue.message}"
                    for issue in shown
                )
                hidden = len(issues) - len(shown)
                extra = f"\n... y {hidden} error(es) mas." if hidden > 0 else ""
                raise ValueError(
                    "Validacion fallida para carga a core. "
                    "Los datos se cargaron en staging, pero se aborta core por errores:\n"
                    f"{details}{extra}"
                )
            # Logica core pendiente de implementar.
            load_core(sheets)
        update_status(load_id, "done", "Carga finalizada")
    except Exception as exc:  # noqa: BLE001
        update_status(load_id, "error", str(exc))
        raise


if __name__ == "__main__":
    main()
