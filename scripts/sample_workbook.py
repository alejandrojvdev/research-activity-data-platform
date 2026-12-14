"""Create and validate a small, entirely fictional research workbook offline."""
from pathlib import Path
import sys

import pandas as pd
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "src"))
from etl.extract.excel_reader import read_excel
from etl.import_schema import build_manual_dataframe
from etl.transform.validators import filter_valid_rows


def records():
    topics = ("Movilidad urbana", "Agua y energía", "Accesibilidad digital")
    authors = ("Alba Ejemplo", "Bruno Ficticio", "Celia Muestra")
    pubs, projects, reports = [], [], []
    for i, topic in enumerate(topics):
        year = 2022 + i
        author = authors[i]
        projects.append({
            "codigo_proyecto*": f"DEMO-0{i+1}",
            "titulo_proyecto*": f"{topic} en Ciudad Ejemplo",
            "fecha_inicio*": f"{year}-01-01",
            "fecha_fin": f"{year+1}-12-31",
            "investigadores_principales": author,
            "entidad_financiadora": "Fundación de Ejemplo",
            "financiacion": (12000, 18500, 24000)[i],
        })
        reports.append({"titulo_informe*": f"Balance de {topic.lower()}",
                        "anio": year + 1, "autores": author})
        for j in range(i + 2):
            pubs.append({
                "titulo_publicacion*": f"{topic} en el distrito {j+1}",
                "tipo_publicacion*": "Artículo en revista internacional",
                "anio": year, "autores": author, "num_paginas": 8 + j,
                "revista_referencia": "Revista de Ejemplo",
                "descripcion": "Registro sintético para demostración.",
            })
    return {"PUBLICACIONES": pubs, "PROYECTOS_INVESTIGACION": projects, "INFORMES": reports}


def build(destination):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("xb") as stream, pd.ExcelWriter(stream, engine="openpyxl") as writer:
        for name, rows in records().items():
            df = pd.concat([build_manual_dataframe(name, row) for row in rows], ignore_index=True)
            df.to_excel(writer, sheet_name=name, index=False)
            sheet = writer.sheets[name]
            sheet.freeze_panes = "B2"
            sheet.auto_filter.ref = sheet.dimensions
            sheet.row_dimensions[1].height = 23
            for cell in sheet[1]:
                cell.font = Font(name="Calibri", bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", fgColor="17365D")
                col = get_column_letter(cell.column)
                width = max(len(str(item.value or "")) for item in sheet[col])
                sheet.column_dimensions[col].width = min(width + 5, 58)
    valid, issues = filter_valid_rows(read_excel(destination))
    counts = {name: len(df) for name, df in valid.items()}
    if issues or counts != {k: len(v) for k, v in records().items()}:
        raise ValueError(f"Unexpected sample validation result: {counts}, {issues}")
    return counts


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "raw" / "data.xlsx"
    if path.exists():
        raise SystemExit("File already exists. Pass a new output path to keep the original.")
    print(build(path))
