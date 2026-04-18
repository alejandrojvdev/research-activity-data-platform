from __future__ import annotations

from app_api.services.assistant.documents import build_publication_document


def test_build_publication_document_includes_metadata_and_text():
    document = build_publication_document(
        {
            "id": 15,
            "titulo_publicacion": "Accesibilidad y NLP",
            "tipo_publicacion": "Articulo",
            "anio": 2024,
            "editorial": "Editorial Demo",
            "revista_referencia": "Revista Demo",
            "descripcion": "Analisis de sistemas de accesibilidad.",
            "doi": "10.1234/demo",
            "isbn": None,
            "nipo": None,
            "autores": "Ana Perez, Luis Gomez",
        }
    )

    assert document.table == "core.publicacion"
    assert document.record_id == "15"
    assert "Accesibilidad y NLP" in document.content
    assert "Ana Perez, Luis Gomez" in document.content
    assert "10.1234/demo" in document.snippet
