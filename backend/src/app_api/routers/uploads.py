"""Endpoint de subida de Excel que reutiliza el ETL existente."""
from __future__ import annotations

import json
import logging
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd
from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel

from app_api.auth.dependencies import get_current_active_user
from app_api.auth.schemas import UserPublic
from app_api.services.assistant import get_assistant_service
from app_api.services.assistant.errors import AssistantConfigurationError
from etl.extract.excel_reader import read_excel
from etl.import_schema import build_manual_dataframe, list_import_sheets
from etl.load_core.loader import load_core
from etl.load_stg.writer import load_staging
from etl.shared.audit import compute_hash_bytes, register_load, register_virtual_load, update_status
from etl.transform.validators import filter_valid_rows
from etl.config import settings


router = APIRouter(prefix="/uploads", tags=["uploads"])
logger = logging.getLogger(__name__)


class ManualUploadPayload(BaseModel):
    sheet: str
    values: dict[str, str | int | float | None]


def _build_upload_response(
    load_id: int,
    filename: str,
    sheets: dict[str, pd.DataFrame],
    valid_sheets: dict[str, pd.DataFrame],
    summary,
    issues,
) -> dict[str, object]:
    # El frontend necesita saber tanto lo insertado como lo rechazado por hoja
    # para poder explicar la carga sin consultar otra vez a la API.
    issue_count_by_sheet: dict[str, int] = {}
    for issue in issues:
        issue_count_by_sheet[issue.sheet] = issue_count_by_sheet.get(issue.sheet, 0) + 1

    return {
        "load_id": load_id,
        "filename": filename,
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


def _process_uploaded_sheets(
    *,
    load_id: int,
    filename: str,
    source_file: str,
    sheets: dict[str, pd.DataFrame],
) -> dict[str, object]:
    # Flujo comun entre Excel y formulario manual: staging -> validacion -> core.
    load_staging(sheets, source_file=source_file, load_audit_id=load_id)
    valid_sheets, issues = filter_valid_rows(sheets)
    summary = load_core(valid_sheets)
    status = "done_with_warnings" if issues else "done"
    message = f"Carga finalizada. Insertados en core: {summary.inserted_rows}. Incidencias: {len(issues)}"
    update_status(load_id, status, message)
    return _build_upload_response(load_id, filename, sheets, valid_sheets, summary, issues)


def _trigger_assistant_reindex() -> None:
    # El reindexado se deja en background para no bloquear la respuesta del upload.
    if not settings.ai_auto_reindex_on_upload:
        return
    try:
        get_assistant_service().reindex()
    except AssistantConfigurationError:
        logger.info("Asistente IA sin OPENAI_API_KEY; se omite reindexado automatico.")
    except Exception as exc:  # noqa: BLE001
        logger.warning("Fallo el reindexado automatico del asistente: %s", exc)


@router.get("/manual/schema")
async def get_manual_import_schema() -> dict[str, object]:
    # El formulario del frontend se construye dinamicamente a partir de esta metadata.
    return {"sheets": list_import_sheets()}


@router.post("/excel")
async def upload_excel(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    _current_user: UserPublic = Depends(get_current_active_user),
) -> dict[str, object]:
    # El fichero se guarda temporalmente solo para reutilizar el lector ETL
    # y poder registrar la carga con hash y tamano reales.
    suffix = Path(file.filename or "input.xlsx").suffix or ".xlsx"
    with NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        temp_path = Path(tmp.name)
        content = await file.read()
        tmp.write(content)

    load_id = register_load(temp_path, source_user="web-ui")
    try:
        sheets = read_excel(temp_path)
        response = _process_uploaded_sheets(
            load_id=load_id,
            filename=file.filename or temp_path.name,
            source_file=file.filename or temp_path.name,
            sheets=sheets,
        )
        background_tasks.add_task(_trigger_assistant_reindex)
        return response
    except Exception as exc:  # noqa: BLE001
        update_status(load_id, "error", str(exc))
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        temp_path.unlink(missing_ok=True)


@router.post("/manual")
async def upload_manual(
    payload: ManualUploadPayload,
    background_tasks: BackgroundTasks,
    _current_user: UserPublic = Depends(get_current_active_user),
) -> dict[str, object]:
    # La carga manual se transforma primero a un DataFrame con la misma forma
    # que una hoja Excel para reaprovechar el mismo pipeline ETL.
    try:
        dataframe = build_manual_dataframe(payload.sheet, payload.values)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    filename = f"manual_{payload.sheet.lower()}.json"
    payload_dict = payload.model_dump() if hasattr(payload, "model_dump") else payload.dict()
    content = json.dumps(payload_dict, ensure_ascii=False, sort_keys=True).encode("utf-8")
    load_id = register_virtual_load(
        filename=filename,
        filesize=len(content),
        filehash=compute_hash_bytes(content),
        source_user="web-ui-manual",
    )

    try:
        sheets = {payload.sheet: dataframe}
        response = _process_uploaded_sheets(
            load_id=load_id,
            filename=f"Entrada manual - {payload.sheet}",
            source_file=filename,
            sheets=sheets,
        )
        background_tasks.add_task(_trigger_assistant_reindex)
        return response
    except Exception as exc:  # noqa: BLE001
        update_status(load_id, "error", str(exc))
        raise HTTPException(status_code=400, detail=str(exc)) from exc
