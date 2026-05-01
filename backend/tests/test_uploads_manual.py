from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi import BackgroundTasks
from fastapi import HTTPException

from app_api.routers import uploads


@pytest.mark.anyio
async def test_manual_schema_endpoint_lists_excel_sheets():
    payload = await uploads.get_manual_import_schema()

    assert len(payload["sheets"]) == 8
    assert payload["sheets"][0]["name"] == "PUBLICACIONES"
    assert payload["sheets"][0]["fields"][0]["column"] == "titulo_publicacion*"
    assert payload["sheets"][0]["fields"][0]["required"] is True
    divulgacion_sheet = next(sheet for sheet in payload["sheets"] if sheet["name"] == "ACTIVIDADES_DIVULGACION")
    assert any(field["column"] == "tipo_impacto" for field in divulgacion_sheet["fields"])
    assert any(field["column"] == "ambito_geografico" for field in divulgacion_sheet["fields"])


@pytest.mark.anyio
async def test_manual_upload_builds_dataframe_and_reuses_import_pipeline(monkeypatch):
    captured = {}

    def fake_register_virtual_load(filename, filesize, filehash, source_user=None):
        captured["audit"] = {
            "filename": filename,
            "filesize": filesize,
            "filehash": filehash,
            "source_user": source_user,
        }
        return 77

    def fake_load_staging(sheets, source_file, load_audit_id=None):
        captured["sheets"] = sheets
        captured["source_file"] = source_file
        captured["load_audit_id"] = load_audit_id

    def fake_filter_valid_rows(sheets):
        return sheets, []

    def fake_load_core(valid_sheets):
        captured["valid_sheets"] = valid_sheets
        return SimpleNamespace(inserted_rows=1, per_sheet={"PUBLICACIONES": 1})

    def fake_update_status(load_id, status, message=None):
        captured["status"] = (load_id, status, message)

    monkeypatch.setattr(uploads, "register_virtual_load", fake_register_virtual_load)
    monkeypatch.setattr(uploads, "load_staging", fake_load_staging)
    monkeypatch.setattr(uploads, "filter_valid_rows", fake_filter_valid_rows)
    monkeypatch.setattr(uploads, "load_core", fake_load_core)
    monkeypatch.setattr(uploads, "update_status", fake_update_status)

    payload = uploads.ManualUploadPayload(
        sheet="PUBLICACIONES",
        values={
            "titulo_publicacion*": "Articulo de prueba",
            "tipo_publicacion*": "Libro nacional",
            "anio": "2024",
        },
    )

    response = await uploads.upload_manual(payload, BackgroundTasks())

    assert response["load_id"] == 77
    assert response["inserted_rows"] == 1
    assert response["sheet_summaries"][0]["sheet"] == "PUBLICACIONES"
    assert response["sheet_summaries"][0]["accepted_rows"] == 1
    assert response["issues"] == []

    dataframe = captured["sheets"]["PUBLICACIONES"]
    assert list(dataframe.columns[:4]) == [
        "titulo_publicacion*",
        "tipo_publicacion*",
        "anio",
        "autores",
    ]
    assert dataframe.iloc[0]["titulo_publicacion*"] == "Articulo de prueba"
    assert dataframe.iloc[0]["tipo_publicacion*"] == "Libro nacional"
    assert dataframe.iloc[0]["anio"] == "2024"
    assert dataframe.iloc[0]["autores"] == ""
    assert captured["source_file"] == "manual_publicaciones.json"
    assert captured["load_audit_id"] == 77
    assert captured["audit"]["source_user"] == "web-ui-manual"
    assert captured["status"][1] == "done"


@pytest.mark.anyio
async def test_manual_upload_rejects_completely_empty_form():
    payload = uploads.ManualUploadPayload(sheet="PUBLICACIONES", values={})

    with pytest.raises(HTTPException) as exc_info:
        await uploads.upload_manual(payload, BackgroundTasks())

    assert exc_info.value.status_code == 400
    assert "al menos un campo" in str(exc_info.value.detail)


def test_manual_dataframe_keeps_both_divulgacion_fields():
    dataframe = uploads.build_manual_dataframe(
        "ACTIVIDADES_DIVULGACION",
        {
            "titulo_actividad*": "Jornada 1",
            "fecha_celebracion": "2024-05-12",
            "tipo_actividad*": "Seminarios",
            "tipo_impacto": "Institucional",
            "ambito_geografico": "Nacional",
        },
    )

    assert "tipo_impacto" in dataframe.columns
    assert "ambito_geografico" in dataframe.columns
    assert dataframe.iloc[0]["tipo_impacto"] == "Institucional"
    assert dataframe.iloc[0]["ambito_geografico"] == "Nacional"
