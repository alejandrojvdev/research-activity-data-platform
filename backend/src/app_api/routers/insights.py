"""Endpoints agregados para dashboards por pestaña."""
from __future__ import annotations

from collections.abc import Iterator

from fastapi import APIRouter, Depends
import psycopg

from app_api.db import get_connection


router = APIRouter(prefix="/insights", tags=["insights"])


def _rows(cur: psycopg.Cursor) -> list[dict]:
    return [dict(row) for row in cur.fetchall()]


@router.get("/publications")
def publications_summary(
    conn: psycopg.Connection = Depends(get_connection),
) -> dict[str, object]:
    metrics = dict(
        conn.execute(
            """
            SELECT
              COUNT(*)::INTEGER AS total_publications,
              COUNT(*) FILTER (WHERE doi IS NOT NULL)::INTEGER AS with_doi,
              COUNT(*) FILTER (WHERE isbn IS NOT NULL)::INTEGER AS with_isbn,
              COUNT(*) FILTER (WHERE editorial_id IS NOT NULL)::INTEGER AS with_editorial,
              COUNT(DISTINCT tipo_publicacion)::INTEGER AS publication_types,
              MAX(anio)::INTEGER AS latest_year
            FROM core.publicacion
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
    editorial_stats = _rows(
        conn.execute(
            """
            SELECT COALESCE(e.nombre, 'Sin editorial') AS editorial, COUNT(*)::INTEGER AS total
            FROM core.publicacion p
            LEFT JOIN core.editorial e ON e.id = p.editorial_id
            GROUP BY COALESCE(e.nombre, 'Sin editorial')
            ORDER BY total DESC, editorial ASC
            LIMIT 12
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
        "editorial_stats": editorial_stats,
        "rows": rows,
    }


@router.get("/people")
def people_summary(
    conn: psycopg.Connection = Depends(get_connection),
) -> dict[str, object]:
    metrics = dict(
        conn.execute(
            """
            WITH person_activity AS (
              SELECT
                pi.id,
                pi.nombre,
                COUNT(DISTINCT pp.id_publicacion)::INTEGER AS publications,
                COUNT(DISTINCT ppr.codigo_proyecto)::INTEGER AS projects,
                COUNT(DISTINCT pin.id_informe)::INTEGER AS reports,
                COUNT(DISTINCT pprop.id_propiedad)::INTEGER AS properties,
                COUNT(DISTINCT pprem.id_premio)::INTEGER AS awards
              FROM core.personal_investigacion pi
              LEFT JOIN core.personal_publicacion pp ON pp.id_personal = pi.id
              LEFT JOIN core.personal_proyecto ppr ON ppr.id_personal = pi.id
              LEFT JOIN core.personal_informe pin ON pin.id_personal = pi.id
              LEFT JOIN core.personal_propiedad pprop ON pprop.id_personal = pi.id
              LEFT JOIN core.personal_premio pprem ON pprem.id_personal = pi.id
              GROUP BY pi.id, pi.nombre
            )
            SELECT
              COUNT(*)::INTEGER AS total_people,
              COUNT(*) FILTER (WHERE publications > 0)::INTEGER AS with_publications,
              COUNT(*) FILTER (WHERE projects > 0)::INTEGER AS with_projects,
              COUNT(*) FILTER (WHERE reports > 0)::INTEGER AS with_reports,
              COUNT(*) FILTER (WHERE properties > 0)::INTEGER AS with_properties,
              COUNT(*) FILTER (WHERE awards > 0)::INTEGER AS with_awards,
              COUNT(*) FILTER (
                WHERE (
                  CASE WHEN publications > 0 THEN 1 ELSE 0 END +
                  CASE WHEN projects > 0 THEN 1 ELSE 0 END +
                  CASE WHEN reports > 0 THEN 1 ELSE 0 END +
                  CASE WHEN properties > 0 THEN 1 ELSE 0 END +
                  CASE WHEN awards > 0 THEN 1 ELSE 0 END
                ) >= 2
              )::INTEGER AS multi_domain_people
            FROM person_activity
            """
        ).fetchone()
    )
    domain_presence = _rows(
        conn.execute(
            """
            WITH person_activity AS (
              SELECT
                pi.id,
                COUNT(DISTINCT pp.id_publicacion)::INTEGER AS publications,
                COUNT(DISTINCT ppr.codigo_proyecto)::INTEGER AS projects,
                COUNT(DISTINCT pin.id_informe)::INTEGER AS reports,
                COUNT(DISTINCT pprop.id_propiedad)::INTEGER AS properties,
                COUNT(DISTINCT pprem.id_premio)::INTEGER AS awards
              FROM core.personal_investigacion pi
              LEFT JOIN core.personal_publicacion pp ON pp.id_personal = pi.id
              LEFT JOIN core.personal_proyecto ppr ON ppr.id_personal = pi.id
              LEFT JOIN core.personal_informe pin ON pin.id_personal = pi.id
              LEFT JOIN core.personal_propiedad pprop ON pprop.id_personal = pi.id
              LEFT JOIN core.personal_premio pprem ON pprem.id_personal = pi.id
              GROUP BY pi.id
            )
            SELECT 'Publicaciones' AS domain, COUNT(*) FILTER (WHERE publications > 0)::INTEGER AS people
            FROM person_activity
            UNION ALL
            SELECT 'Proyectos', COUNT(*) FILTER (WHERE projects > 0)::INTEGER FROM person_activity
            UNION ALL
            SELECT 'Informes', COUNT(*) FILTER (WHERE reports > 0)::INTEGER FROM person_activity
            UNION ALL
            SELECT 'Patentes y marcas', COUNT(*) FILTER (WHERE properties > 0)::INTEGER FROM person_activity
            UNION ALL
            SELECT 'Premios', COUNT(*) FILTER (WHERE awards > 0)::INTEGER FROM person_activity
            """
        )
    )
    domain_mix = _rows(
        conn.execute(
            """
            WITH person_activity AS (
              SELECT
                pi.id,
                (
                  CASE WHEN COUNT(DISTINCT pp.id_publicacion) > 0 THEN 1 ELSE 0 END +
                  CASE WHEN COUNT(DISTINCT ppr.codigo_proyecto) > 0 THEN 1 ELSE 0 END +
                  CASE WHEN COUNT(DISTINCT pin.id_informe) > 0 THEN 1 ELSE 0 END +
                  CASE WHEN COUNT(DISTINCT pprop.id_propiedad) > 0 THEN 1 ELSE 0 END +
                  CASE WHEN COUNT(DISTINCT pprem.id_premio) > 0 THEN 1 ELSE 0 END
                )::INTEGER AS active_domains
              FROM core.personal_investigacion pi
              LEFT JOIN core.personal_publicacion pp ON pp.id_personal = pi.id
              LEFT JOIN core.personal_proyecto ppr ON ppr.id_personal = pi.id
              LEFT JOIN core.personal_informe pin ON pin.id_personal = pi.id
              LEFT JOIN core.personal_propiedad pprop ON pprop.id_personal = pi.id
              LEFT JOIN core.personal_premio pprem ON pprem.id_personal = pi.id
              GROUP BY pi.id
            )
            SELECT active_domains, COUNT(*)::INTEGER AS total_people
            FROM person_activity
            GROUP BY active_domains
            ORDER BY active_domains ASC
            """
        )
    )
    rows = _rows(
        conn.execute(
            """
            SELECT
              pi.id,
              pi.nombre,
              COUNT(DISTINCT pp.id_publicacion)::INTEGER AS publications,
              COUNT(DISTINCT ppr.codigo_proyecto)::INTEGER AS projects,
              COUNT(DISTINCT pin.id_informe)::INTEGER AS reports,
              COUNT(DISTINCT pprop.id_propiedad)::INTEGER AS properties,
              COUNT(DISTINCT pprem.id_premio)::INTEGER AS awards,
              (
                COUNT(DISTINCT pp.id_publicacion) +
                COUNT(DISTINCT ppr.codigo_proyecto) +
                COUNT(DISTINCT pin.id_informe) +
                COUNT(DISTINCT pprop.id_propiedad) +
                COUNT(DISTINCT pprem.id_premio)
              )::INTEGER AS total_contributions
            FROM core.personal_investigacion pi
            LEFT JOIN core.personal_publicacion pp ON pp.id_personal = pi.id
            LEFT JOIN core.personal_proyecto ppr ON ppr.id_personal = pi.id
            LEFT JOIN core.personal_informe pin ON pin.id_personal = pi.id
            LEFT JOIN core.personal_propiedad pprop ON pprop.id_personal = pi.id
            LEFT JOIN core.personal_premio pprem ON pprem.id_personal = pi.id
            GROUP BY pi.id, pi.nombre
            ORDER BY total_contributions DESC, pi.nombre ASC
            """
        )
    )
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
    outreach_scopes = _rows(
        conn.execute(
            """
            SELECT ambito_geografico, COUNT(*)::INTEGER AS total
            FROM core.actividad_divulgacion
            GROUP BY ambito_geografico
            ORDER BY total DESC, ambito_geografico ASC
            """
        )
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
            """
            SELECT
              id,
              titulo_actividad,
              fecha_celebracion,
              tipo_actividad,
              ambito_geografico,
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
              COUNT(*)::INTEGER AS total_theses,
              COUNT(DISTINCT tipo_proyecto)::INTEGER AS thesis_types,
              COUNT(*) FILTER (WHERE tutor IS NOT NULL)::INTEGER AS with_tutor,
              MIN(fecha_defensa) AS first_defense,
              MAX(fecha_defensa) AS latest_defense
            FROM core.proyecto_fin_estudios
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
            SELECT director, COUNT(*)::INTEGER AS total
            FROM core.proyecto_fin_estudios
            GROUP BY director
            ORDER BY total DESC, director ASC
            LIMIT 10
            """
        )
    )
    rows = _rows(
        conn.execute(
            """
            SELECT
              id,
              titulo,
              tipo_proyecto,
              autor,
              fecha_publicacion,
              fecha_defensa,
              director,
              tutor,
              descripcion
            FROM core.proyecto_fin_estudios
            ORDER BY fecha_defensa DESC NULLS LAST, titulo ASC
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
