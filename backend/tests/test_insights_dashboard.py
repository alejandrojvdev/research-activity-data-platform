from __future__ import annotations

from app_api.routers import insights


class FakeCursor:
    def __init__(self, rows: list[dict]):
        self._rows = rows

    def fetchall(self) -> list[dict]:
        return self._rows


class FakeColumnConnection:
    def __init__(self, columns: list[str]):
        self.columns = columns
        self.queries: list[str] = []

    def execute(self, query: str) -> FakeCursor:
        self.queries.append(query)
        return FakeCursor([{"column_name": column} for column in self.columns])


def test_divulgacion_columns_detects_current_schema() -> None:
    conn = FakeColumnConnection(["id", "tipo_impacto", "ambito_geografico"])

    assert insights._divulgacion_columns(conn) == ("tipo_impacto", "ambito_geografico")
    assert "information_schema.columns" in conn.queries[0]


def test_divulgacion_columns_keeps_legacy_compatibility() -> None:
    conn = FakeColumnConnection(["id", "ambito_geografico"])

    assert insights._divulgacion_columns(conn) == ("ambito_geografico", None)


def test_people_summary_computes_metrics_from_activity_rows(monkeypatch) -> None:
    rows = [
        {
            "id": 1,
            "nombre": "Ana Lopez",
            "publications": 2,
            "projects": 1,
            "reports": 0,
            "properties": 0,
            "awards": 0,
            "theses": 0,
            "total_contributions": 3,
        },
        {
            "id": 2,
            "nombre": "Carlos Ruiz",
            "publications": 0,
            "projects": 0,
            "reports": 1,
            "properties": 1,
            "awards": 1,
            "theses": 1,
            "total_contributions": 4,
        },
        {
            "id": 3,
            "nombre": "Marta Perez",
            "publications": 0,
            "projects": 0,
            "reports": 0,
            "properties": 0,
            "awards": 0,
            "theses": 0,
            "total_contributions": 0,
        },
    ]
    monkeypatch.setattr(insights, "_build_people_activity", lambda conn: rows)

    result = insights.people_summary(conn=object())

    assert result["metrics"] == {
        "total_people": 3,
        "with_publications": 1,
        "with_projects": 1,
        "with_reports": 1,
        "with_properties": 1,
        "with_awards": 1,
        "with_theses": 1,
        "multi_domain_people": 2,
    }
    assert result["domain_presence"] == [
        {"domain": "Publicaciones", "people": 1},
        {"domain": "Proyectos", "people": 1},
        {"domain": "Informes", "people": 1},
        {"domain": "Patentes y marcas", "people": 1},
        {"domain": "Premios", "people": 1},
        {"domain": "TFEs dirigidos", "people": 1},
    ]
    assert result["domain_mix"] == [
        {"active_domains": 0, "total_people": 1},
        {"active_domains": 2, "total_people": 1},
        {"active_domains": 4, "total_people": 1},
    ]
    assert result["rows"] == rows
