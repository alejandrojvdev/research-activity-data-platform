from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from app_api.services.assistant.catalog import build_schema_documents


@dataclass(frozen=True)
class IndexDocument:
    doc_id: str
    source_type: str
    table: str
    record_id: str | None
    label: str
    snippet: str
    content: str
    tab: str

    def metadata(self) -> dict[str, str]:
        # La metadata es lo que luego usa Chroma para filtrar por tipo o pestaña.
        return {
            "source_type": self.source_type,
            "table": self.table,
            "record_id": self.record_id or "",
            "label": self.label,
            "snippet": self.snippet,
            "tab": self.tab,
        }


def _compact(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    return " ".join(text.split())


def _join_non_empty(parts: list[str]) -> str:
    return ". ".join(part for part in parts if part)


def _make_doc_id(source_type: str, table: str, record_id: str | None) -> str:
    key = record_id if record_id else "global"
    return f"{source_type}:{table}:{key}"


def build_publication_document(row: Mapping[str, Any]) -> IndexDocument:
    # Cada builder traduce una fila SQL a un fragmento textual legible por embeddings.
    record_id = str(row["id"])
    label = _compact(row.get("titulo_publicacion")) or f"Publicación {record_id}"
    content = _join_non_empty(
        [
            f"Publicación: {label}",
            f"Tipo: {_compact(row.get('tipo_publicacion'))}",
            f"Año: {_compact(row.get('anio'))}",
            f"Editorial: {_compact(row.get('editorial'))}",
            f"Revista: {_compact(row.get('revista_referencia'))}",
            f"Autores: {_compact(row.get('autores'))}",
            f"Descripción: {_compact(row.get('descripcion'))}",
            f"DOI: {_compact(row.get('doi'))}",
            f"ISBN: {_compact(row.get('isbn'))}",
            f"NIPO: {_compact(row.get('nipo'))}",
        ]
    )
    snippet = _join_non_empty(
        [
            label,
            f"Autores: {_compact(row.get('autores'))}",
            f"DOI: {_compact(row.get('doi'))}",
        ]
    )[:320]
    return IndexDocument(
        doc_id=_make_doc_id("table_row", "core.publicacion", record_id),
        source_type="table_row",
        table="core.publicacion",
        record_id=record_id,
        label=label,
        snippet=snippet,
        content=content,
        tab="Publicaciones",
    )


def build_project_document(row: Mapping[str, Any]) -> IndexDocument:
    record_id = _compact(row.get("codigo"))
    label = _compact(row.get("titulo_proyecto")) or record_id or "Proyecto"
    content = _join_non_empty(
        [
            f"Proyecto: {label}",
            f"Código: {record_id}",
            f"Entidad financiadora: {_compact(row.get('entidad_financiadora'))}",
            f"Fecha inicio: {_compact(row.get('fecha_inicio'))}",
            f"Fecha fin: {_compact(row.get('fecha_fin'))}",
            f"Financiación: {_compact(row.get('financiacion'))}",
            f"Investigadores: {_compact(row.get('investigadores'))}",
            f"Comentarios: {_compact(row.get('comentarios'))}",
        ]
    )
    snippet = _join_non_empty(
        [
            label,
            f"Financiadora: {_compact(row.get('entidad_financiadora'))}",
            f"Fechas: {_compact(row.get('fecha_inicio'))} - {_compact(row.get('fecha_fin'))}",
        ]
    )[:320]
    return IndexDocument(
        doc_id=_make_doc_id("table_row", "core.proyecto", record_id),
        source_type="table_row",
        table="core.proyecto",
        record_id=record_id,
        label=label,
        snippet=snippet,
        content=content,
        tab="Proyectos",
    )


def build_report_document(row: Mapping[str, Any]) -> IndexDocument:
    record_id = str(row["id"])
    label = _compact(row.get("titulo_informe")) or f"Informe {record_id}"
    content = _join_non_empty(
        [
            f"Informe: {label}",
            f"Año: {_compact(row.get('anio'))}",
            f"Fecha inicio: {_compact(row.get('fecha_inicio'))}",
            f"Autores: {_compact(row.get('autores'))}",
            f"Descripción: {_compact(row.get('descripcion'))}",
        ]
    )
    return IndexDocument(
        doc_id=_make_doc_id("table_row", "core.informe", record_id),
        source_type="table_row",
        table="core.informe",
        record_id=record_id,
        label=label,
        snippet=content[:320],
        content=content,
        tab="Informes",
    )


def build_person_document(row: Mapping[str, Any]) -> IndexDocument:
    record_id = str(row["id"])
    label = _compact(row.get("nombre")) or f"Persona {record_id}"
    content = _join_non_empty(
        [
            f"Investigador/a: {label}",
            f"Alias: {_compact(row.get('aliases'))}",
            f"Publicaciones: {_compact(row.get('publications'))}",
            f"Proyectos: {_compact(row.get('projects'))}",
            f"Informes: {_compact(row.get('reports'))}",
            f"Propiedades: {_compact(row.get('properties'))}",
            f"Premios: {_compact(row.get('awards'))}",
            f"TFEs dirigidos: {_compact(row.get('theses'))}",
            f"Contribuciones totales: {_compact(row.get('total_contributions'))}",
        ]
    )
    return IndexDocument(
        doc_id=_make_doc_id("table_row", "core.personal_investigacion", record_id),
        source_type="table_row",
        table="core.personal_investigacion",
        record_id=record_id,
        label=label,
        snippet=content[:320],
        content=content,
        tab="Autores",
    )


def build_property_document(row: Mapping[str, Any]) -> IndexDocument:
    record_id = str(row["id"])
    label = _compact(row.get("nombre")) or f"Propiedad {record_id}"
    content = _join_non_empty(
        [
            f"Propiedad intelectual o software: {label}",
            f"Tipo: {_compact(row.get('tipo'))}",
            f"País: {_compact(row.get('pais'))}",
            f"Fecha solicitud: {_compact(row.get('fecha_solicitud'))}",
            f"Fecha concesión: {_compact(row.get('fecha_concesion'))}",
            f"Número de registro: {_compact(row.get('num_registro'))}",
            f"Número de solicitud: {_compact(row.get('num_solicitud'))}",
            f"Titulares: {_compact(row.get('entidades_titulares'))}",
            f"Empresas explotadoras: {_compact(row.get('empresas_explotadoras'))}",
            f"Investigadores relacionados: {_compact(row.get('investigadores'))}",
            f"Descripción: {_compact(row.get('descripcion'))}",
        ]
    )
    return IndexDocument(
        doc_id=_make_doc_id("table_row", "core.propiedad_intelectual_software", record_id),
        source_type="table_row",
        table="core.propiedad_intelectual_software",
        record_id=record_id,
        label=label,
        snippet=content[:320],
        content=content,
        tab="Patentes y marcas",
    )


def build_trademark_document(row: Mapping[str, Any]) -> IndexDocument:
    record_id = str(row["id"])
    label = _compact(row.get("nombre")) or f"Marca {record_id}"
    content = _join_non_empty(
        [
            f"Registro de marca: {label}",
            f"Tipo: {_compact(row.get('tipo'))}",
            f"Fecha: {_compact(row.get('fecha'))}",
            f"Marca nacional: {_compact(row.get('marca_nacional'))}",
        ]
    )
    return IndexDocument(
        doc_id=_make_doc_id("table_row", "core.registro_marca", record_id),
        source_type="table_row",
        table="core.registro_marca",
        record_id=record_id,
        label=label,
        snippet=content[:320],
        content=content,
        tab="Patentes y marcas",
    )


def build_award_document(row: Mapping[str, Any]) -> IndexDocument:
    record_id = str(row["id"])
    label = _compact(row.get("titulo")) or f"Premio {record_id}"
    content = _join_non_empty(
        [
            f"Premio: {label}",
            f"Año: {_compact(row.get('anio'))}",
            f"Tipo: {_compact(row.get('tipo_premio'))}",
            f"Convocatoria: {_compact(row.get('convocatoria'))}",
            f"Categoría: {_compact(row.get('categoria'))}",
            f"Personas reconocidas: {_compact(row.get('personal'))}",
        ]
    )
    return IndexDocument(
        doc_id=_make_doc_id("table_row", "core.premio", record_id),
        source_type="table_row",
        table="core.premio",
        record_id=record_id,
        label=label,
        snippet=content[:320],
        content=content,
        tab="Premios",
    )


def build_outreach_document(row: Mapping[str, Any]) -> IndexDocument:
    record_id = str(row["id"])
    label = _compact(row.get("titulo_actividad")) or f"Actividad divulgación {record_id}"
    content = _join_non_empty(
        [
            f"Actividad de divulgación: {label}",
            f"Fecha: {_compact(row.get('fecha_celebracion'))}",
            f"Tipo: {_compact(row.get('tipo_actividad'))}",
            f"Impacto: {_compact(row.get('tipo_impacto'))}",
            f"Ámbito: {_compact(row.get('ambito_geografico'))}",
            f"Entidad organizadora: {_compact(row.get('entidad_organizadora'))}",
            f"Observaciones: {_compact(row.get('observaciones'))}",
        ]
    )
    return IndexDocument(
        doc_id=_make_doc_id("table_row", "core.actividad_divulgacion", record_id),
        source_type="table_row",
        table="core.actividad_divulgacion",
        record_id=record_id,
        label=label,
        snippet=content[:320],
        content=content,
        tab="Divulgación y formación",
    )


def build_training_document(row: Mapping[str, Any]) -> IndexDocument:
    record_id = str(row["id"])
    label = _compact(row.get("titulo")) or f"Actividad formación {record_id}"
    content = _join_non_empty(
        [
            f"Actividad de formación: {label}",
            f"Fecha inicio: {_compact(row.get('fecha_inicio'))}",
            f"Fecha fin: {_compact(row.get('fecha_fin'))}",
            f"Horas: {_compact(row.get('horas'))}",
            f"Tipo: {_compact(row.get('tipo_formacion'))}",
            f"Entidad acogedora: {_compact(row.get('entidad_acogedora'))}",
            f"Ubicación: {_compact(row.get('ubicacion'))}",
        ]
    )
    return IndexDocument(
        doc_id=_make_doc_id("table_row", "core.actividad_formacion", record_id),
        source_type="table_row",
        table="core.actividad_formacion",
        record_id=record_id,
        label=label,
        snippet=content[:320],
        content=content,
        tab="Divulgación y formación",
    )


def build_thesis_document(row: Mapping[str, Any]) -> IndexDocument:
    record_id = str(row["id"])
    label = _compact(row.get("titulo")) or f"TFE {record_id}"
    content = _join_non_empty(
        [
            f"Proyecto fin de estudios: {label}",
            f"Tipo: {_compact(row.get('tipo_proyecto'))}",
            f"Autor: {_compact(row.get('autor'))}",
            f"Tutor: {_compact(row.get('tutor'))}",
            f"Director: {_compact(row.get('director'))}",
            f"Fecha publicación: {_compact(row.get('fecha_publicacion'))}",
            f"Fecha defensa: {_compact(row.get('fecha_defensa'))}",
            f"Descripción: {_compact(row.get('descripcion'))}",
        ]
    )
    return IndexDocument(
        doc_id=_make_doc_id("table_row", "core.proyecto_fin_estudios", record_id),
        source_type="table_row",
        table="core.proyecto_fin_estudios",
        record_id=record_id,
        label=label,
        snippet=content[:320],
        content=content,
        tab="TFEs",
    )


def build_schema_index_documents() -> list[IndexDocument]:
    # Los documentos de esquema ayudan al asistente cuando la pregunta es más
    # conceptual que estrictamente orientada a registros concretos.
    documents: list[IndexDocument] = []
    for item in build_schema_documents():
        record_id = item["table"]
        documents.append(
            IndexDocument(
                doc_id=_make_doc_id("schema_doc", "schema_catalog", record_id),
                source_type="schema_doc",
                table=item["table"],
                record_id=record_id,
                label=item["label"],
                snippet=item["snippet"],
                content=item["content"],
                tab=item["tab"],
            )
        )
    return documents
