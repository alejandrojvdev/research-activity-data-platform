"""Exercise the Excel round trip without a live database or an API key."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from sample_workbook import build, read_excel, filter_valid_rows


def test_workbook(tmp_path):
    path = tmp_path / "demo.xlsx"
    assert build(path) == {"PUBLICACIONES": 9, "PROYECTOS_INVESTIGACION": 3, "INFORMES": 3}
    with pytest.raises(FileExistsError):
        build(path)
    sheets = read_excel(path)
    sheets["PUBLICACIONES"].loc[0, "anio"] = "not-a-year"
    valid, issues = filter_valid_rows(sheets)
    assert len(valid["PUBLICACIONES"]) == 8
    assert len(issues) == 1
    assert issues[0].row == 2
