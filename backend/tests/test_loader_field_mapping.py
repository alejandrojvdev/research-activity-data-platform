from __future__ import annotations

import pandas as pd

from etl.load_core.loader import (
    _insert_divulgacion,
    _insert_formacion,
    _insert_divulgacion,
    _insert_informes,
    _insert_pfe,
    _insert_premios,
    _insert_proyectos,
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


class ExistingRowConn(FakeConn):
    def __init__(self, existing_sql_fragments: list[str]):
        super().__init__()
        self.existing_sql_fragments = existing_sql_fragments

    def execute(self, sql, params=()):
        self.calls.append((sql, params))
        if any(fragment in sql for fragment in self.existing_sql_fragments):
            return FakeCursor({"id": 999})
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
                "revista_referencia": "Revista Institucional",
                "descripcion": "Descripcion pub",
            }
        ]
    )
    propiedad = pd.DataFrame(
        [
            {
                "tipo_registro*": "Patente",
                "nombre*": "Sistema X",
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
                "tipo_impacto": "Institucional",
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
    assert publication_params[4] == "Revista Institucional"

    propiedad_sql, propiedad_params = _find_call(conn, "INSERT INTO core.propiedad_intelectual_software")
    assert "descripcion" in propiedad_sql
    assert propiedad_params[3] == "Descripcion propiedad"

    informe_sql, informe_params = _find_call(conn, "INSERT INTO core.informe")
    assert "descripcion" in informe_sql
    assert informe_params[3] == "Descripcion informe"

    divulgacion_sql, divulgacion_params = _find_call(conn, "INSERT INTO core.actividad_divulgacion")
    assert "tipo_impacto" in divulgacion_sql
    assert "ambito_geografico" in divulgacion_sql
    assert divulgacion_params[3] == "Institucional"
    assert divulgacion_params[4] == "Nacional"
    assert "observaciones" in divulgacion_sql
    assert divulgacion_params[6] == "Con streaming"


def test_loader_maps_legacy_divulgacion_scope_column_to_tipo_impacto():
    conn = FakeConn()

    divulgacion = pd.DataFrame(
        [
            {
                "titulo_actividad*": "Jornada legacy",
                "fecha_celebracion": "2024-05-12",
                "tipo_actividad*": "Charla",
                "ambito_geografico": "Institucional",
            }
        ]
    )

    _insert_divulgacion(conn, divulgacion)

    _, divulgacion_params = _find_call(conn, "INSERT INTO core.actividad_divulgacion")
    assert divulgacion_params[3] == "Institucional"
    assert divulgacion_params[4] is None


def test_loader_links_tfe_directors_with_personal_investigacion():
    conn = FakeConn()

    _insert_pfe(
        conn,
        pd.DataFrame(
            [
                {
                    "titulo*": "TFE 2",
                    "tipo_proyecto*": "TFM",
                    "autor*": "Autor 2",
                    "director": "Ana Perez y Luis Gomez",
                }
            ]
        ),
        person_cache={},
    )

    bridge_inserts = [params for sql, params in conn.calls if "INSERT INTO core.personal_proyecto_fin_estudios" in sql]

    assert len(bridge_inserts) == 2
    assert bridge_inserts[0] == (1, 2)
    assert bridge_inserts[1] == (1, 3)


def test_loader_skips_inserting_rows_that_already_exist_in_core():
    conn = ExistingRowConn(
        [
            "FROM core.publicacion",
            "SELECT 1 AS id FROM core.proyecto",
            "FROM core.propiedad_intelectual_software",
            "FROM core.registro_marca",
            "FROM core.informe",
            "FROM core.premio",
            "FROM core.proyecto_fin_estudios",
            "FROM core.actividad_formacion",
            "FROM core.actividad_divulgacion",
        ]
    )

    _insert_publicaciones(
        conn,
        pd.DataFrame(
            [{"titulo_publicacion*": "Titulo 1", "tipo_publicacion*": "Articulo", "anio": "2024", "doi": "10.1/test"}]
        ),
        person_cache={},
        editorial_cache={},
    )
    _insert_proyectos(
        conn,
        pd.DataFrame(
            [{"codigo_proyecto*": "P-1", "titulo_proyecto*": "Proyecto 1", "fecha_inicio*": "2024-01-01"}]
        ),
        person_cache={},
    )
    _insert_propiedad(
        conn,
        pd.DataFrame(
            [{"tipo_registro*": "Marca", "nombre*": "Marca X", "marca_nacional": "SI"}]
        ),
        person_cache={},
    )
    _insert_informes(
        conn,
        pd.DataFrame(
            [{"titulo_informe*": "Informe 1", "anio": "2024", "descripcion": "Descripcion informe"}]
        ),
        person_cache={},
    )
    _insert_premios(
        conn,
        pd.DataFrame(
            [{"titulo_premio*": "Premio 1", "tipo_premio*": "Institucional", "anio": "2024"}]
        ),
        person_cache={},
    )
    _insert_pfe(
        conn,
        pd.DataFrame(
            [{"titulo*": "TFE 1", "tipo_proyecto*": "TFG", "autor*": "Autor 1", "fecha_publicacion": "2024-01-01"}]
        ),
        person_cache={},
    )
    _insert_formacion(
        conn,
        pd.DataFrame(
            [{"titulo*": "Curso 1", "tipo_formacion*": "Curso", "fecha_inicio": "2024-01-01", "horas": "10"}]
        ),
    )
    _insert_divulgacion(
        conn,
        pd.DataFrame(
            [{"titulo_actividad*": "Charla 1", "fecha_celebracion": "2024-01-01", "tipo_actividad*": "Charla"}]
        ),
    )

    insert_statements = [sql for sql, _ in conn.calls if sql.lstrip().startswith("INSERT INTO core.")]
    assert all("INSERT INTO core.publicacion" not in sql for sql in insert_statements)
    assert all("INSERT INTO core.proyecto (" not in sql for sql in insert_statements)
    assert all("INSERT INTO core.propiedad_intelectual_software" not in sql for sql in insert_statements)
    assert all("INSERT INTO core.registro_marca" not in sql for sql in insert_statements)
    assert all("INSERT INTO core.informe" not in sql for sql in insert_statements)
    assert all("INSERT INTO core.premio" not in sql for sql in insert_statements)
    assert all("INSERT INTO core.proyecto_fin_estudios" not in sql for sql in insert_statements)
    assert all("INSERT INTO core.actividad_formacion" not in sql for sql in insert_statements)
    assert all("INSERT INTO core.actividad_divulgacion" not in sql for sql in insert_statements)
