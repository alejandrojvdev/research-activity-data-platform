"""Endpoints agregados para dashboards por pestaña."""
from __future__ import annotations

from collections import Counter

from fastapi import APIRouter, Depends
import psycopg

from app_api.db import get_connection


router = APIRouter(prefix="/insights", tags=["insights"])


def _rows(cur: psycopg.Cursor) -> list[dict]:
    # Los endpoints devuelven JSON listo para frontend; se trabaja siempre
    # con listas de diccionarios para mantener el formato homogeno.
    return [dict(row) for row in cur.fetchall()]


def _divulgacion_columns(conn: psycopg.Connection) -> tuple[str | None, str | None]:
    # Hay compatibilidad con versiones previas donde solo existia un campo
    # para impacto/ambito. Esta deteccion evita romper instalaciones antiguas.
    columns = {
        row["column_name"]
        for row in _rows(
            conn.execute(
                """
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'core'
                  AND table_name = 'actividad_divulgacion'
                """
            )
        )
    }
    impact_column = "tipo_impacto" if "tipo_impacto" in columns else None
    scope_column = "ambito_geografico" if "ambito_geografico" in columns else None

    if impact_column is None and scope_column is not None:
        # Compatibilidad con BDs previas a la separacion del campo.
        return scope_column, None
    return impact_column, scope_column


def _build_people_activity(
    conn: psycopg.Connection,
) -> list[dict[str, int | str]]:
    # Este agregado base se reutiliza para la pestana de autores y sintetiza
    # toda la actividad de cada persona en los principales dominios de core.
    return _rows(
        conn.execute(
            """
            SELECT
              pi.id,
              pi.nombre,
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
            ORDER BY total_contributions DESC, pi.nombre ASC
            """
        )
    )


@router.get("/publications")
def publications_summary(
    conn: psycopg.Connection = Depends(get_connection),
) -> dict[str, object]:
    # El frontend consume un unico payload con metricas, graficos y tabla.
    metrics = dict(
        conn.execute(
            """
            SELECT
              COUNT(*)::INTEGER AS total_publications,
              COUNT(DISTINCT tipo_publicacion)::INTEGER AS publication_types,
              COUNT(DISTINCT pp.id_personal)::INTEGER AS unique_authors,
              COUNT(DISTINCT CASE WHEN author_counts.total_authors > 1 THEN p.id END)::INTEGER AS collaborative_publications
            FROM core.publicacion p
            LEFT JOIN (
              SELECT id_publicacion, COUNT(DISTINCT id_personal)::INTEGER AS total_authors
              FROM core.personal_publicacion
              GROUP BY id_publicacion
            ) author_counts ON author_counts.id_publicacion = p.id
            LEFT JOIN core.personal_publicacion pp ON pp.id_publicacion = p.id
            """
        ).fetchone()
    )
    type_stats = _rows(
        conn.execute(
            """
            SELECT tipo_publicacion, COUNT(*)::INTEGER AS total
            FROM core.publicacion
            GROUP BY tipo_publicacion
            ORDER BY total DESC, tipo_publicacion ASC
            """
        )
    )
    year_stats = _rows(
        conn.execute(
            """
            SELECT anio AS year, COUNT(*)::INTEGER AS total
            FROM core.publicacion
            WHERE anio IS NOT NULL
            GROUP BY year
            ORDER BY year ASC
            """
        )
    )
    author_stats = _rows(
        conn.execute(
            """
            SELECT pi.nombre, COUNT(*)::INTEGER AS total
            FROM core.personal_publicacion pp
            JOIN core.personal_investigacion pi ON pi.id = pp.id_personal
            GROUP BY pi.nombre
            ORDER BY total DESC, pi.nombre ASC
            LIMIT 10
            """
        )
    )
    collaboration_stats = _rows(
        conn.execute(
            """
            SELECT
              CONCAT(pi_left.nombre, ' / ', pi_right.nombre) AS pair,
              COUNT(*)::INTEGER AS total
            FROM core.personal_publicacion pp_left
            JOIN core.personal_publicacion pp_right
              ON pp_right.id_publicacion = pp_left.id_publicacion
             AND pp_right.id_personal > pp_left.id_personal
            JOIN core.personal_investigacion pi_left ON pi_left.id = pp_left.id_personal
            JOIN core.personal_investigacion pi_right ON pi_right.id = pp_right.id_personal
            GROUP BY pair
            ORDER BY total DESC, pair ASC
            LIMIT 10
            """
        )
    )
    rows = _rows(
        conn.execute(
            """
            SELECT
              p.id,
              p.titulo_publicacion,
              p.tipo_publicacion,
              p.anio,
              e.nombre AS editorial,
              p.doi,
              COALESCE(STRING_AGG(pi.nombre, ', ' ORDER BY pi.nombre), '') AS autores
            FROM core.publicacion p
            LEFT JOIN core.editorial e ON e.id = p.editorial_id
            LEFT JOIN core.personal_publicacion pp ON pp.id_publicacion = p.id
            LEFT JOIN core.personal_investigacion pi ON pi.id = pp.id_personal
            GROUP BY p.id, e.nombre
            ORDER BY p.anio DESC NULLS LAST, p.titulo_publicacion ASC
            """
        )
    )
    return {
        "metrics": metrics,
        "type_stats": type_stats,
        "year_stats": year_stats,
        "author_stats": author_stats,
        "collaboration_stats": collaboration_stats,
        "rows": rows,
    }


@router.get("/people")
def people_summary(
    conn: psycopg.Connection = Depends(get_connection),
) -> dict[str, object]:
    # Parte de un agregado comun y despues calcula metricas derivadas en Python
    # para no repetir subconsultas costosas varias veces.
    rows = _build_people_activity(conn)
    total_people = len(rows)
    with_publications = sum(1 for row in rows if int(row["publications"]) > 0)
    with_projects = sum(1 for row in rows if int(row["projects"]) > 0)
    with_reports = sum(1 for row in rows if int(row["reports"]) > 0)
    with_properties = sum(1 for row in rows if int(row["properties"]) > 0)
    with_awards = sum(1 for row in rows if int(row["awards"]) > 0)
    with_theses = sum(1 for row in rows if int(row["theses"]) > 0)

    active_domains_counter = Counter(
        sum(
            1
            for value in (
                int(row["publications"]),
                int(row["projects"]),
                int(row["reports"]),
                int(row["properties"]),
                int(row["awards"]),
                int(row["theses"]),
            )
            if value > 0
        )
        for row in rows
    )

    metrics = {
        "total_people": total_people,
        "with_publications": with_publications,
        "with_projects": with_projects,
        "with_reports": with_reports,
        "with_properties": with_properties,
        "with_awards": with_awards,
        "with_theses": with_theses,
        "multi_domain_people": sum(total for domains, total in active_domains_counter.items() if domains >= 2),
    }
    domain_presence = [
        {"domain": "Publicaciones", "people": with_publications},
        {"domain": "Proyectos", "people": with_projects},
        {"domain": "Informes", "people": with_reports},
        {"domain": "Patentes y marcas", "people": with_properties},
        {"domain": "Premios", "people": with_awards},
        {"domain": "TFEs dirigidos", "people": with_theses},
    ]
    domain_mix = [
        {"active_domains": active_domains, "total_people": people_count}
        for active_domains, people_count in sorted(active_domains_counter.items())
    ]
    return {
        "metrics": metrics,
        "domain_presence": domain_presence,
        "domain_mix": domain_mix,
        "rows": rows,
    }


@router.get("/projects")
def projects_summary(
    conn: psycopg.Connection = Depends(get_connection),
) -> dict[str, object]:
    metrics = dict(
        conn.execute(
            """
            SELECT
              COUNT(*)::INTEGER AS total_projects,
              COUNT(*) FILTER (
                WHERE fecha_inicio <= CURRENT_DATE
                  AND (fecha_fin IS NULL OR fecha_fin >= CURRENT_DATE)
              )::INTEGER AS active_projects,
              COUNT(DISTINCT entidad_financiadora)::INTEGER AS funders,
              MIN(fecha_inicio) AS first_start,
              MAX(fecha_fin) AS last_end
            FROM core.proyecto
            """
        ).fetchone()
    )
    start_years = _rows(
        conn.execute(
            """
            SELECT EXTRACT(YEAR FROM fecha_inicio)::INTEGER AS year, COUNT(*)::INTEGER AS total
            FROM core.proyecto
            GROUP BY year
            ORDER BY year ASC
            """
        )
    )
    funders = _rows(
        conn.execute(
            """
            SELECT entidad_financiadora, COUNT(*)::INTEGER AS total
            FROM core.proyecto
            GROUP BY entidad_financiadora
            ORDER BY total DESC, entidad_financiadora ASC
            """
        )
    )
    rows = _rows(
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
              COUNT(DISTINCT pp.id_personal)::INTEGER AS researchers
            FROM core.proyecto p
            LEFT JOIN core.personal_proyecto pp ON pp.codigo_proyecto = p.codigo
            GROUP BY p.codigo
            ORDER BY p.fecha_inicio DESC, p.codigo ASC
            """
        )
    )
    return {
        "metrics": metrics,
        "start_years": start_years,
        "funders": funders,
        "rows": rows,
    }


@router.get("/property")
def property_summary(
    conn: psycopg.Connection = Depends(get_connection),
) -> dict[str, object]:
    metrics = dict(
        conn.execute(
            """
            SELECT
              COUNT(*)::INTEGER AS total_records,
              COUNT(*) FILTER (WHERE tipo ILIKE '%marca%')::INTEGER AS trademarks,
              COUNT(*) FILTER (WHERE tipo NOT ILIKE '%marca%')::INTEGER AS patents_and_software,
              COUNT(*) FILTER (WHERE num_registro IS NOT NULL)::INTEGER AS with_registration_number,
              COUNT(*) FILTER (WHERE num_solicitud IS NOT NULL)::INTEGER AS with_application_number,
              COUNT(DISTINCT pais)::INTEGER AS countries
            FROM core.propiedad_intelectual_software
            """
        ).fetchone()
    )
    type_stats = _rows(
        conn.execute(
            """
            SELECT tipo, COUNT(*)::INTEGER AS total
            FROM core.propiedad_intelectual_software
            GROUP BY tipo
            ORDER BY total DESC, tipo ASC
            """
        )
    )
    year_stats = _rows(
        conn.execute(
            """
            SELECT EXTRACT(YEAR FROM fecha_concesion)::INTEGER AS year, COUNT(*)::INTEGER AS total
            FROM core.propiedad_intelectual_software
            WHERE fecha_concesion IS NOT NULL
            GROUP BY year
            ORDER BY year ASC
            """
        )
    )
    country_stats = _rows(
        conn.execute(
            """
            SELECT COALESCE(pais, 'Sin país') AS pais, COUNT(*)::INTEGER AS total
            FROM core.propiedad_intelectual_software
            GROUP BY COALESCE(pais, 'Sin país')
            ORDER BY total DESC, pais ASC
            """
        )
    )
    patent_rows = _rows(
        conn.execute(
            """
            SELECT
              p.id,
              p.tipo,
              p.nombre,
              p.fecha_concesion,
              p.fecha_solicitud,
              p.pais,
              p.num_registro,
              p.num_solicitud,
              p.entidades_titulares,
              p.empresas_explotadoras,
              p.descripcion,
              COUNT(DISTINCT pp.id_personal)::INTEGER AS researchers
            FROM core.propiedad_intelectual_software p
            LEFT JOIN core.personal_propiedad pp ON pp.id_propiedad = p.id
            GROUP BY p.id
            ORDER BY p.fecha_concesion DESC NULLS LAST, p.nombre ASC
            """
        )
    )
    trademark_rows = _rows(
        conn.execute(
            """
            SELECT
              id,
              fecha,
              tipo,
              nombre,
              marca_nacional
            FROM core.registro_marca
            ORDER BY fecha DESC NULLS LAST, nombre ASC
            """
        )
    )
    return {
        "metrics": metrics,
        "type_stats": type_stats,
        "year_stats": year_stats,
        "country_stats": country_stats,
        "patent_rows": patent_rows,
        "trademark_rows": trademark_rows,
    }


@router.get("/reports")
def reports_summary(
    conn: psycopg.Connection = Depends(get_connection),
) -> dict[str, object]:
    metrics = dict(
        conn.execute(
            """
            SELECT
              COUNT(*)::INTEGER AS total_reports,
              COUNT(DISTINCT anio)::INTEGER AS active_years,
              MIN(anio)::INTEGER AS first_year,
              MAX(anio)::INTEGER AS latest_year,
              COUNT(DISTINCT pi.id)::INTEGER AS unique_authors
            FROM core.informe i
            LEFT JOIN core.personal_informe pif ON pif.id_informe = i.id
            LEFT JOIN core.personal_investigacion pi ON pi.id = pif.id_personal
            """
        ).fetchone()
    )
    year_stats = _rows(
        conn.execute(
            """
            SELECT anio AS year, COUNT(*)::INTEGER AS total
            FROM core.informe
            WHERE anio IS NOT NULL
            GROUP BY anio
            ORDER BY year ASC
            """
        )
    )
    author_stats = _rows(
        conn.execute(
            """
            SELECT pi.nombre, COUNT(*)::INTEGER AS total
            FROM core.personal_informe pif
            JOIN core.personal_investigacion pi ON pi.id = pif.id_personal
            GROUP BY pi.nombre
            ORDER BY total DESC, pi.nombre ASC
            LIMIT 10
            """
        )
    )
    rows = _rows(
        conn.execute(
            """
            SELECT
              i.id,
              i.titulo_informe,
              i.anio,
              i.descripcion,
              COALESCE(STRING_AGG(pi.nombre, ', ' ORDER BY pi.nombre), '') AS autores,
              COUNT(DISTINCT pi.id)::INTEGER AS author_count
            FROM core.informe i
            LEFT JOIN core.personal_informe pif ON pif.id_informe = i.id
            LEFT JOIN core.personal_investigacion pi ON pi.id = pif.id_personal
            GROUP BY i.id
            ORDER BY i.anio DESC NULLS LAST, i.titulo_informe ASC
            """
        )
    )
    return {
        "metrics": metrics,
        "year_stats": year_stats,
        "author_stats": author_stats,
        "rows": rows,
    }


@router.get("/engagement")
def engagement_summary(
    conn: psycopg.Connection = Depends(get_connection),
) -> dict[str, object]:
    # Esta vista agrega dos dominios distintos porque en la UI comparten pestana.
    impact_column, scope_column = _divulgacion_columns(conn)
    impact_expr = f"{impact_column}" if impact_column else "NULL::TEXT"
    scope_expr = f"{scope_column}" if scope_column else "NULL::TEXT"
    metrics = dict(
        conn.execute(
            """
            SELECT
              (SELECT COUNT(*) FROM core.actividad_divulgacion)::INTEGER AS outreach_total,
              (SELECT COUNT(*) FROM core.actividad_formacion)::INTEGER AS training_total,
              (
                (SELECT COUNT(*) FROM core.actividad_divulgacion) +
                (SELECT COUNT(*) FROM core.actividad_formacion)
              )::INTEGER AS total_activities,
              (SELECT COUNT(DISTINCT entidad_organizadora) FROM core.actividad_divulgacion)::INTEGER AS outreach_organizers,
              (SELECT COUNT(DISTINCT entidad_acogedora) FROM core.actividad_formacion)::INTEGER AS training_hosts
            """
        ).fetchone()
    )
    outreach_years = _rows(
        conn.execute(
            """
            SELECT EXTRACT(YEAR FROM fecha_celebracion)::INTEGER AS year, COUNT(*)::INTEGER AS total
            FROM core.actividad_divulgacion
            WHERE fecha_celebracion IS NOT NULL
            GROUP BY year
            ORDER BY year ASC
            """
        )
    )
    outreach_types = _rows(
        conn.execute(
            """
            SELECT tipo_actividad, COUNT(*)::INTEGER AS total
            FROM core.actividad_divulgacion
            GROUP BY tipo_actividad
            ORDER BY total DESC, tipo_actividad ASC
            """
        )
    )
    outreach_impacts = (
        _rows(
            conn.execute(
                f"""
                SELECT {impact_expr} AS tipo_impacto, COUNT(*)::INTEGER AS total
                FROM core.actividad_divulgacion
                GROUP BY 1
                ORDER BY total DESC, 1 ASC
                """
            )
        )
        if impact_column
        else []
    )
    outreach_scopes = (
        _rows(
            conn.execute(
                f"""
                SELECT {scope_expr} AS ambito_geografico, COUNT(*)::INTEGER AS total
                FROM core.actividad_divulgacion
                GROUP BY 1
                ORDER BY total DESC, 1 ASC
                """
            )
        )
        if scope_column
        else []
    )
    training_types = _rows(
        conn.execute(
            """
            SELECT tipo_formacion, COUNT(*)::INTEGER AS total
            FROM core.actividad_formacion
            GROUP BY tipo_formacion
            ORDER BY total DESC, tipo_formacion ASC
            """
        )
    )
    training_locations = _rows(
        conn.execute(
            """
            SELECT ubicacion, COUNT(*)::INTEGER AS total
            FROM core.actividad_formacion
            GROUP BY ubicacion
            ORDER BY total DESC, ubicacion ASC
            """
        )
    )
    outreach_rows = _rows(
        conn.execute(
            f"""
            SELECT
              id,
              titulo_actividad,
              fecha_celebracion,
              tipo_actividad,
              {impact_expr} AS tipo_impacto,
              {scope_expr} AS ambito_geografico,
              entidad_organizadora,
              observaciones
            FROM core.actividad_divulgacion
            ORDER BY fecha_celebracion DESC, titulo_actividad ASC
            """
        )
    )
    training_rows = _rows(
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
            ORDER BY fecha_inicio DESC NULLS LAST, titulo ASC
            """
        )
    )
    return {
        "metrics": metrics,
        "outreach_years": outreach_years,
        "outreach_types": outreach_types,
        "outreach_impacts": outreach_impacts,
        "outreach_scopes": outreach_scopes,
        "training_types": training_types,
        "training_locations": training_locations,
        "outreach_rows": outreach_rows,
        "training_rows": training_rows,
    }


@router.get("/awards")
def awards_summary(
    conn: psycopg.Connection = Depends(get_connection),
) -> dict[str, object]:
    metrics = dict(
        conn.execute(
            """
            SELECT
              COUNT(*)::INTEGER AS total_awards,
              COUNT(*) FILTER (WHERE tipo_premio ILIKE '%recibido%')::INTEGER AS received_awards,
              COUNT(*) FILTER (WHERE tipo_premio ILIKE '%otorgado%')::INTEGER AS granted_awards,
              MIN(anio)::INTEGER AS first_year,
              MAX(anio)::INTEGER AS latest_year,
              COUNT(DISTINCT pi.id)::INTEGER AS people_recognized
            FROM core.premio p
            LEFT JOIN core.personal_premio pp ON pp.id_premio = p.id
            LEFT JOIN core.personal_investigacion pi ON pi.id = pp.id_personal
            """
        ).fetchone()
    )
    year_stats = _rows(
        conn.execute(
            """
            SELECT anio AS year, COUNT(*)::INTEGER AS total
            FROM core.premio
            WHERE anio IS NOT NULL
            GROUP BY anio
            ORDER BY year ASC
            """
        )
    )
    type_stats = _rows(
        conn.execute(
            """
            SELECT tipo_premio, COUNT(*)::INTEGER AS total
            FROM core.premio
            GROUP BY tipo_premio
            ORDER BY total DESC, tipo_premio ASC
            """
        )
    )
    people_stats = _rows(
        conn.execute(
            """
            SELECT pi.nombre, COUNT(*)::INTEGER AS total
            FROM core.personal_premio pp
            JOIN core.personal_investigacion pi ON pi.id = pp.id_personal
            GROUP BY pi.nombre
            ORDER BY total DESC, pi.nombre ASC
            LIMIT 10
            """
        )
    )
    rows = _rows(
        conn.execute(
            """
            SELECT
              p.id,
              p.titulo,
              p.anio,
              p.tipo_premio,
              p.convocatoria,
              p.categoria,
              COALESCE(STRING_AGG(pi.nombre, ', ' ORDER BY pi.nombre), '') AS personal
            FROM core.premio p
            LEFT JOIN core.personal_premio pp ON pp.id_premio = p.id
            LEFT JOIN core.personal_investigacion pi ON pi.id = pp.id_personal
            GROUP BY p.id
            ORDER BY p.anio DESC NULLS LAST, p.titulo ASC
            """
        )
    )
    return {
        "metrics": metrics,
        "year_stats": year_stats,
        "type_stats": type_stats,
        "people_stats": people_stats,
        "rows": rows,
    }


@router.get("/theses")
def theses_summary(
    conn: psycopg.Connection = Depends(get_connection),
) -> dict[str, object]:
    metrics = dict(
        conn.execute(
            """
            SELECT
              COUNT(DISTINCT pfe.id)::INTEGER AS total_theses,
              COUNT(DISTINCT pfe.tipo_proyecto)::INTEGER AS thesis_types,
              COUNT(DISTINCT ppfe.id_personal)::INTEGER AS directors
            FROM core.proyecto_fin_estudios pfe
            LEFT JOIN core.personal_proyecto_fin_estudios ppfe
              ON ppfe.id_proyecto_fin_estudios = pfe.id
            """
        ).fetchone()
    )
    type_stats = _rows(
        conn.execute(
            """
            SELECT tipo_proyecto, COUNT(*)::INTEGER AS total
            FROM core.proyecto_fin_estudios
            GROUP BY tipo_proyecto
            ORDER BY total DESC, tipo_proyecto ASC
            """
        )
    )
    defense_years = _rows(
        conn.execute(
            """
            SELECT EXTRACT(YEAR FROM fecha_defensa)::INTEGER AS year, COUNT(*)::INTEGER AS total
            FROM core.proyecto_fin_estudios
            WHERE fecha_defensa IS NOT NULL
            GROUP BY year
            ORDER BY year ASC
            """
        )
    )
    director_stats = _rows(
        conn.execute(
            """
            SELECT pi.nombre AS director, COUNT(DISTINCT ppfe.id_proyecto_fin_estudios)::INTEGER AS total
            FROM core.personal_proyecto_fin_estudios ppfe
            JOIN core.personal_investigacion pi ON pi.id = ppfe.id_personal
            GROUP BY pi.nombre
            ORDER BY total DESC, pi.nombre ASC
            LIMIT 10
            """
        )
    )
    rows = _rows(
        conn.execute(
            """
            SELECT
              pfe.id,
              pfe.titulo,
              pfe.tipo_proyecto,
              pfe.autor,
              pfe.fecha_publicacion,
              pfe.fecha_defensa,
              COALESCE(STRING_AGG(DISTINCT pi.nombre, ', ' ORDER BY pi.nombre), pfe.director) AS director,
              pfe.tutor,
              pfe.descripcion
            FROM core.proyecto_fin_estudios pfe
            LEFT JOIN core.personal_proyecto_fin_estudios ppfe
              ON ppfe.id_proyecto_fin_estudios = pfe.id
            LEFT JOIN core.personal_investigacion pi ON pi.id = ppfe.id_personal
            GROUP BY pfe.id
            ORDER BY pfe.fecha_defensa DESC NULLS LAST, pfe.titulo ASC
            """
        )
    )
    return {
        "metrics": metrics,
        "type_stats": type_stats,
        "defense_years": defense_years,
        "director_stats": director_stats,
        "rows": rows,
    }
