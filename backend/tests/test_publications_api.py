from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app_api.routers import publications


class FakeCursor:
    def __init__(self, rows: list[dict]):
        self._rows = rows

    def fetchall(self) -> list[dict]:
        return self._rows

    def fetchone(self) -> dict | None:
        return self._rows[0] if self._rows else None


class FakePublicationConnection:
    def __init__(self) -> None:
        self.queries: list[tuple[str, tuple | None]] = []

    def execute(self, query: str, params: tuple | None = None) -> FakeCursor:
        self.queries.append((query, params))
        compact_query = " ".join(query.split())
        if compact_query.startswith("SELECT p.id, p.titulo_publicacion"):
            return FakeCursor(
                [
                    {
                        "id": 10,
                        "titulo_publicacion": "Articulo A",
                        "tipo_publicacion": "Libro nacional",
                        "anio": 2024,
                        "editorial": "Editorial UC3M",
                        "doi": None,
                    }
                ]
            )
        raise AssertionError(f"Consulta no esperada: {compact_query}")


def _client_for(conn: FakePublicationConnection) -> TestClient:
    app = FastAPI()
    app.include_router(publications.router, prefix="/api")
    app.dependency_overrides[publications.get_connection] = lambda: conn
    return TestClient(app)


def test_list_publications_endpoint_returns_serialized_rows() -> None:
    conn = FakePublicationConnection()
    client = _client_for(conn)

    response = client.get("/api/publications")

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": 10,
            "titulo_publicacion": "Articulo A",
            "tipo_publicacion": "Libro nacional",
            "anio": 2024,
            "editorial": "Editorial UC3M",
            "doi": None,
        }
    ]
