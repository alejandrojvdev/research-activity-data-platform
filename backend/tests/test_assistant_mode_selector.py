from __future__ import annotations

from app_api.services.assistant.mode_selector import select_assistant_mode


def test_select_assistant_mode_for_sql_question():
    assert select_assistant_mode("Que autor tiene mas publicaciones?") == "sql"


def test_select_assistant_mode_for_rag_question():
    assert select_assistant_mode("Resume las actividades de divulgacion relacionadas con accesibilidad") == "rag"


def test_select_assistant_mode_for_hybrid_question():
    assert select_assistant_mode("Que tendencias observas entre publicaciones y proyectos?") == "hybrid"
