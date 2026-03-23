"""Endpoint de subida de Excel que reutiliza el ETL existente."""
from __future__ import annotations

from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import APIRouter, File, HTTPException, UploadFile

from etl.extract.excel_reader import read_excel
from etl.load_core.loader import load_core
from etl.load_stg.writer import load_staging
from etl.shared.audit import register_load, update_status
from etl.transform.validators import filter_valid_rows


router = APIRouter(prefix="/uploads", tags=["uploads"])


@router.post("/excel")
async def upload_excel(file: UploadFile = File(...)) -> dict[str, object]:
    suffix = Path(file.filename or "input.xlsx").suffix or ".xlsx"
    with NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        temp_path = Path(tmp.name)
        content = await file.read()
        tmp.write(content)

    load_id = register_load(temp_path, source_user="web-ui")
    try:
        sheets = read_excel(temp_path)
        load_staging(sheets, source_file=file.filename or temp_path.name, load_audit_id=load_id)
        valid_sheets, issues = filter_valid_rows(sheets)
        summary = load_core(valid_sheets)
        issue_count_by_sheet: dict[str, int] = {}
        for issue in issues:
            issue_count_by_sheet[issue.sheet] = issue_count_by_sheet.get(issue.sheet, 0) + 1
        status = "done_with_warnings" if issues else "done"
        message = f"Carga finalizada. Insertados en core: {summary.inserted_rows}. Incidencias: {len(issues)}"
        update_status(load_id, status, message)
        return {
            "load_id": load_id,
            "filename": file.filename or temp_path.name,
            "inserted_rows": summary.inserted_rows,
            "sheet_summaries": [
                {
                    "sheet": sheet_name,
                    "source_rows": len(sheet_df),
                    "accepted_rows": len(valid_sheets.get(sheet_name, sheet_df.iloc[0:0])),
                    "rejected_rows": len(sheet_df) - len(valid_sheets.get(sheet_name, sheet_df.iloc[0:0])),
                    "inserted_rows": summary.per_sheet.get(sheet_name, 0),
                    "issue_count": issue_count_by_sheet.get(sheet_name, 0),
                }
                for sheet_name, sheet_df in sheets.items()
            ],
            "issues": [
                {
                    "sheet": issue.sheet,
                    "row": issue.row,
                    "column": issue.column,
                    "message": issue.message,
                }
                for issue in issues
            ],
        }
    except Exception as exc:  # noqa: BLE001
        update_status(load_id, "error", str(exc))
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        temp_path.unlink(missing_ok=True)
