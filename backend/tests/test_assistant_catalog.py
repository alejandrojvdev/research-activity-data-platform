from __future__ import annotations

from app_api.services.assistant.catalog import infer_focus_tables, render_schema_context


def test_schema_context_includes_multi_join_routes_for_people_cross_domain_questions():
    focus_tables = infer_focus_tables("Que autores tienen publicaciones y proyectos?", None)
    context = render_schema_context(focus_tables, None)

    assert "core.publicacion.id = core.personal_publicacion.id_publicacion" in context
    assert "core.personal_publicacion.id_personal = core.personal_investigacion.id" in context
    assert "core.personal_proyecto.id_personal = core.personal_investigacion.id" in context
    assert "core.proyecto.codigo = core.personal_proyecto.codigo_proyecto" in context
    assert "COUNT(DISTINCT clave_del_dominio)" in context


def test_focus_tables_include_all_person_domains_for_contribution_questions():
    focus_tables = infer_focus_tables("Ranking de investigadores por contribuciones", "Autores")

    assert "core.publicacion" in focus_tables
    assert "core.proyecto" in focus_tables
    assert "core.informe" in focus_tables
    assert "core.propiedad_intelectual_software" in focus_tables
    assert "core.premio" in focus_tables
    assert "core.proyecto_fin_estudios" in focus_tables
