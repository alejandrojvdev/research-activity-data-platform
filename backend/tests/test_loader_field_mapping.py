from __future__ import annotations

import pandas as pd

from etl.load_core.loader import (
    _insert_divulgacion,
    _insert_informes,
    _insert_propiedad,
    _insert_publicaciones,
)


class FakeCursor:
    def __init__(self, row: dict[str, int] | None = None):
        self._row = row

    def fetchone(self):
        return self._row


class FakeConn:
    def __init__(self):
        self.calls: list[tuple[str, tuple]] = []
        self._next_id = 1

    def execute(self, sql, params=()):
        self.calls.append((sql, params))
        if "RETURNING id" in sql:
            row = {"id": self._next_id}
            self._next_id += 1
            return FakeCursor(row)
        return FakeCursor()


def _find_call(conn: FakeConn, fragment: str) -> tuple[str, tuple]:
    for sql, params in conn.calls:
        if fragment in sql:
            return sql, params
    raise AssertionError(f"No se encontro ninguna llamada SQL con el fragmento: {fragment}")


def test_loader_persists_optional_excel_fields_into_core():
    conn = FakeConn()

    publicaciones = pd.DataFrame(
        [
            {
                "titulo_publicacion*": "Titulo 1",
                "tipo_publicacion*": "Articulo",
                "anio": "2024",
                "revista_referencia": "Revista CESyA",
                "descripcion": "Descripcion pub",
            }
        ]
    )
    propiedad = pd.DataFrame(
        [
            {
                "tipo_registro*": "Patente",
                "nombre*": "Sistema X",
                "ambito": "Internacional",
                "descripcion": "Descripcion propiedad",
            }
        ]
    )
    informes = pd.DataFrame(
        [
            {
                "titulo_informe*": "Informe 1",
                "anio": "2023",
                "descripcion": "Descripcion informe",
            }
        ]
    )
    divulgacion = pd.DataFrame(
        [
            {
                "titulo_actividad*": "Jornada 1",
                "fecha_celebracion": "2024-05-12",
                "tipo_actividad*": "Charla",
                "ambito_geografico": "Nacional",
                "entidad_organizadora": "UC3M",
                "observaciones": "Con streaming",
            }
        ]
    )

    _insert_publicaciones(conn, publicaciones, person_cache={}, editorial_cache={})
    _insert_propiedad(conn, propiedad, person_cache={})
    _insert_informes(conn, informes, person_cache={})
    _insert_divulgacion(conn, divulgacion)

    publication_sql, publication_params = _find_call(conn, "INSERT INTO core.publicacion")
    assert "revista_referencia" in publication_sql
    assert publication_params[4] == "Revista CESyA"

    propiedad_sql, propiedad_params = _find_call(conn, "INSERT INTO core.propiedad_intelectual_software")
    assert "ambito" in propiedad_sql
    assert propiedad_params[3] == "Internacional"

    informe_sql, informe_params = _find_call(conn, "INSERT INTO core.informe")
    assert "descripcion" in informe_sql
    assert informe_params[3] == "Descripcion informe"

    divulgacion_sql, divulgacion_params = _find_call(conn, "INSERT INTO core.actividad_divulgacion")
    assert "observaciones" in divulgacion_sql
    assert divulgacion_params[5] == "Con streaming"
