from __future__ import annotations

from app_api.services.assistant.documents import build_person_document, build_publication_document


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


def test_build_person_document_includes_directed_theses_count():
    document = build_person_document(
        {
            "id": 7,
            "nombre": "Ana Perez",
            "aliases": "",
            "publications": 3,
            "projects": 1,
            "reports": 0,
            "properties": 0,
            "awards": 1,
            "theses": 2,
            "total_contributions": 7,
        }
    )

    assert document.table == "core.personal_investigacion"
    assert "TFEs dirigidos: 2" in document.content
