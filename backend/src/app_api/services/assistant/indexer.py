from __future__ import annotations

from collections.abc import Iterable

import psycopg

from app_api.services.assistant.documents import (
    IndexDocument,
    build_award_document,
    build_outreach_document,
    build_person_document,
    build_project_document,
    build_property_document,
    build_publication_document,
    build_report_document,
    build_schema_index_documents,
    build_thesis_document,
    build_trademark_document,
    build_training_document,
)


def _rows(cur: psycopg.Cursor) -> list[dict]:
    return [dict(row) for row in cur.fetchall()]


def _append_documents(target: list[IndexDocument], rows: Iterable[dict], builder) -> None:
    # Factor comun para recorrer cada dominio y generar documentos homogeneos.
    for row in rows:
        target.append(builder(row))


def build_assistant_documents(conn: psycopg.Connection) -> list[IndexDocument]:
    # Recorre el esquema core y construye el corpus semantico completo del asistente.
    documents: list[IndexDocument] = []

    _append_documents(
        documents,
        _rows(
            conn.execute(
                """
                SELECT
                  pi.id,
                  pi.nombre,
                  COALESCE(STRING_AGG(DISTINCT pa.alias_original, ', ' ORDER BY pa.alias_original), '') AS aliases,
                  COALESCE(pub.publications, 0)::INTEGER AS publications,
                  COALESCE(proj.projects, 0)::INTEGER AS projects,
                  COALESCE(rep.reports, 0)::INTEGER AS reports,
                  COALESCE(prop.properties, 0)::INTEGER AS properties,
                  COALESCE(aw.awards, 0)::INTEGER AS awards,
                  COALESCE(th.theses, 0)::INTEGER AS theses,
                  (
                    COALESCE(pub.publications, 0) +
                    COALESCE(proj.projects, 0) +
                    COALESCE(rep.reports, 0) +
                    COALESCE(prop.properties, 0) +
                    COALESCE(aw.awards, 0) +
                    COALESCE(th.theses, 0)
                  )::INTEGER AS total_contributions
                FROM core.personal_investigacion pi
                LEFT JOIN core.personal_alias pa ON pa.id_personal = pi.id
                LEFT JOIN (
                  SELECT id_personal, COUNT(*)::INTEGER AS publications
                  FROM core.personal_publicacion
                  GROUP BY id_personal
                ) pub ON pub.id_personal = pi.id
                LEFT JOIN (
                  SELECT id_personal, COUNT(*)::INTEGER AS projects
                  FROM core.personal_proyecto
                  GROUP BY id_personal
                ) proj ON proj.id_personal = pi.id
                LEFT JOIN (
                  SELECT id_personal, COUNT(*)::INTEGER AS reports
                  FROM core.personal_informe
                  GROUP BY id_personal
                ) rep ON rep.id_personal = pi.id
                LEFT JOIN (
                  SELECT id_personal, COUNT(*)::INTEGER AS properties
                  FROM core.personal_propiedad
                  GROUP BY id_personal
                ) prop ON prop.id_personal = pi.id
                LEFT JOIN (
                  SELECT id_personal, COUNT(*)::INTEGER AS awards
                  FROM core.personal_premio
                  GROUP BY id_personal
                ) aw ON aw.id_personal = pi.id
                LEFT JOIN (
                  SELECT id_personal, COUNT(*)::INTEGER AS theses
                  FROM core.personal_proyecto_fin_estudios
                  GROUP BY id_personal
                ) th ON th.id_personal = pi.id
                GROUP BY pi.id, pub.publications, proj.projects, rep.reports, prop.properties, aw.awards, th.theses
                """
            )
        ),
        build_person_document,
    )

    _append_documents(
        documents,
        _rows(
            conn.execute(
                """
                SELECT
                  p.id,
                  p.titulo_publicacion,
                  p.tipo_publicacion,
                  p.anio,
                  e.nombre AS editorial,
                  p.revista_referencia,
                  p.descripcion,
                  p.doi,
                  p.isbn,
                  p.nipo,
                  COALESCE(STRING_AGG(DISTINCT pi.nombre, ', ' ORDER BY pi.nombre), '') AS autores
                FROM core.publicacion p
                LEFT JOIN core.editorial e ON e.id = p.editorial_id
                LEFT JOIN core.personal_publicacion pp ON pp.id_publicacion = p.id
                LEFT JOIN core.personal_investigacion pi ON pi.id = pp.id_personal
                GROUP BY p.id, e.nombre
                """
            )
        ),
        build_publication_document,
    )

    _append_documents(
        documents,
        _rows(
            conn.execute(
                """
                SELECT
                  i.id,
                  i.titulo_informe,
                  i.anio,
                  i.fecha_inicio,
                  i.descripcion,
                  COALESCE(STRING_AGG(DISTINCT pi.nombre, ', ' ORDER BY pi.nombre), '') AS autores
                FROM core.informe i
                LEFT JOIN core.personal_informe pif ON pif.id_informe = i.id
                LEFT JOIN core.personal_investigacion pi ON pi.id = pif.id_personal
                GROUP BY i.id
                """
            )
        ),
        build_report_document,
    )

    _append_documents(
        documents,
        _rows(
            conn.execute(
                """
                SELECT
                  p.codigo,
                  p.titulo_proyecto,
                  p.entidad_financiadora,
                  p.fecha_inicio,
                  p.fecha_fin,
                  p.financiacion,
                  p.comentarios,
                  COALESCE(STRING_AGG(DISTINCT pi.nombre, ', ' ORDER BY pi.nombre), '') AS investigadores
                FROM core.proyecto p
                LEFT JOIN core.personal_proyecto pp ON pp.codigo_proyecto = p.codigo
                LEFT JOIN core.personal_investigacion pi ON pi.id = pp.id_personal
                GROUP BY p.codigo
                """
            )
        ),
        build_project_document,
    )

    _append_documents(
        documents,
        _rows(
            conn.execute(
                """
                SELECT
                  p.id,
                  p.tipo,
                  p.nombre,
                  p.fecha_concesion,
                  p.descripcion,
                  p.empresas_explotadoras,
                  p.entidades_titulares,
                  p.num_registro,
                  p.num_solicitud,
                  p.fecha_solicitud,
                  p.pais,
                  COALESCE(STRING_AGG(DISTINCT pi.nombre, ', ' ORDER BY pi.nombre), '') AS investigadores
                FROM core.propiedad_intelectual_software p
                LEFT JOIN core.personal_propiedad pp ON pp.id_propiedad = p.id
                LEFT JOIN core.personal_investigacion pi ON pi.id = pp.id_personal
                GROUP BY p.id
                """
            )
        ),
        build_property_document,
    )

    _append_documents(
        documents,
        _rows(conn.execute("SELECT id, fecha, tipo, nombre, marca_nacional FROM core.registro_marca")),
        build_trademark_document,
    )

    _append_documents(
        documents,
        _rows(
            conn.execute(
                """
                SELECT
                  p.id,
                  p.titulo,
                  p.anio,
                  p.tipo_premio,
                  p.convocatoria,
                  p.categoria,
                  COALESCE(STRING_AGG(DISTINCT pi.nombre, ', ' ORDER BY pi.nombre), '') AS personal
                FROM core.premio p
                LEFT JOIN core.personal_premio pp ON pp.id_premio = p.id
                LEFT JOIN core.personal_investigacion pi ON pi.id = pp.id_personal
                GROUP BY p.id
                """
            )
        ),
        build_award_document,
    )

    _append_documents(
        documents,
        _rows(
            conn.execute(
                """
                SELECT
                  id,
                  titulo_actividad,
                  fecha_celebracion,
                  tipo_actividad,
                  tipo_impacto,
                  ambito_geografico,
                  entidad_organizadora,
                  observaciones
                FROM core.actividad_divulgacion
                """
            )
        ),
        build_outreach_document,
    )

    _append_documents(
        documents,
        _rows(
            conn.execute(
                """
                SELECT
                  id,
                  titulo,
                  fecha_inicio,
                  fecha_fin,
                  horas,
                  tipo_formacion,
                  entidad_acogedora,
                  ubicacion
                FROM core.actividad_formacion
                """
            )
        ),
        build_training_document,
    )

    _append_documents(
        documents,
        _rows(
            conn.execute(
                """
                SELECT
                  pfe.id,
                  pfe.titulo,
                  pfe.tipo_proyecto,
                  pfe.fecha_publicacion,
                  pfe.fecha_defensa,
                  pfe.autor,
                  pfe.tutor,
                  COALESCE(STRING_AGG(DISTINCT pi.nombre, ', ' ORDER BY pi.nombre), pfe.director) AS director,
                  pfe.descripcion
                FROM core.proyecto_fin_estudios pfe
                LEFT JOIN core.personal_proyecto_fin_estudios ppfe
                  ON ppfe.id_proyecto_fin_estudios = pfe.id
                LEFT JOIN core.personal_investigacion pi ON pi.id = ppfe.id_personal
                GROUP BY pfe.id
                """
            )
        ),
        build_thesis_document,
    )

    documents.extend(build_schema_index_documents())
    return documents
