from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TableCatalog:
    name: str
    label: str
    ui_tabs: tuple[str, ...]
    description: str
    important_columns: tuple[str, ...]
    relationships: tuple[str, ...]


TABLE_CATALOG: dict[str, TableCatalog] = {
    "core.personal_investigacion": TableCatalog(
        name="core.personal_investigacion",
        label="Autores / personal investigador",
        ui_tabs=("Autores",),
        description="Catalogo maestro de personas investigadoras que participan en publicaciones, proyectos, informes, premios y propiedades.",
        important_columns=("id", "nombre"),
        relationships=(
            "Se relaciona con publicaciones via core.personal_publicacion",
            "Se relaciona con proyectos via core.personal_proyecto",
            "Se relaciona con informes via core.personal_informe",
            "Se relaciona con propiedades via core.personal_propiedad",
            "Se relaciona con premios via core.personal_premio",
            "Se relaciona con direccion de TFEs via core.personal_proyecto_fin_estudios",
        ),
    ),
    "core.personal_alias": TableCatalog(
        name="core.personal_alias",
        label="Alias de personal",
        ui_tabs=("Autores",),
        description="Alias y variantes de nombre para consolidacion de personal investigador.",
        important_columns=("id", "id_personal", "alias_original", "alias_normalizado", "created_at"),
        relationships=("Cada alias apunta a core.personal_investigacion.id",),
    ),
    "core.personal_duplicate_candidate": TableCatalog(
        name="core.personal_duplicate_candidate",
        label="Posibles duplicados de personal",
        ui_tabs=("Autores",),
        description="Tabla analitica con posibles duplicados detectados entre personas investigadoras.",
        important_columns=("id", "id_personal_a", "id_personal_b", "nombre_a", "nombre_b", "score", "status", "reason"),
        relationships=("Referencia posibles pares de core.personal_investigacion",),
    ),
    "core.editorial": TableCatalog(
        name="core.editorial",
        label="Editoriales",
        ui_tabs=("Publicaciones",),
        description="Editoriales asociadas a publicaciones.",
        important_columns=("id", "nombre"),
        relationships=("Se relaciona con core.publicacion.editorial_id",),
    ),
    "core.publicacion": TableCatalog(
        name="core.publicacion",
        label="Publicaciones",
        ui_tabs=("Publicaciones",),
        description="Produccion cientifica. Contiene titulos, tipologia, ano, revista, descripcion y metadatos documentales como DOI, ISBN o NIPO.",
        important_columns=(
            "id",
            "titulo_publicacion",
            "tipo_publicacion",
            "anio",
            "editorial_id",
            "revista_referencia",
            "descripcion",
            "doi",
            "isbn",
            "nipo",
        ),
        relationships=(
            "Autores via core.personal_publicacion.id_publicacion",
            "Editorial via core.editorial.id = core.publicacion.editorial_id",
        ),
    ),
    "core.personal_publicacion": TableCatalog(
        name="core.personal_publicacion",
        label="Relacion personas-publicaciones",
        ui_tabs=("Publicaciones", "Autores"),
        description="Tabla puente para enlazar cada publicacion con una o varias personas investigadoras.",
        important_columns=("id_publicacion", "id_personal"),
        relationships=("Une core.publicacion con core.personal_investigacion",),
    ),
    "core.informe": TableCatalog(
        name="core.informe",
        label="Informes",
        ui_tabs=("Informes",),
        description="Informes de investigacion con titulo, ano, fecha de inicio y descripcion.",
        important_columns=("id", "titulo_informe", "anio", "fecha_inicio", "descripcion"),
        relationships=("Autores via core.personal_informe",),
    ),
    "core.personal_informe": TableCatalog(
        name="core.personal_informe",
        label="Relacion personas-informes",
        ui_tabs=("Informes", "Autores"),
        description="Tabla puente entre informes y personas investigadoras.",
        important_columns=("id_informe", "id_personal"),
        relationships=("Une core.informe con core.personal_investigacion",),
    ),
    "core.proyecto": TableCatalog(
        name="core.proyecto",
        label="Proyectos",
        ui_tabs=("Proyectos",),
        description="Proyectos de investigacion con codigo, titulo, entidad financiadora, fechas, financiacion y comentarios.",
        important_columns=("codigo", "titulo_proyecto", "entidad_financiadora", "fecha_inicio", "fecha_fin", "financiacion", "comentarios"),
        relationships=("Personas investigadoras via core.personal_proyecto",),
    ),
    "core.personal_proyecto": TableCatalog(
        name="core.personal_proyecto",
        label="Relacion personas-proyectos",
        ui_tabs=("Proyectos", "Autores"),
        description="Tabla puente entre proyectos y personas investigadoras.",
        important_columns=("codigo_proyecto", "id_personal"),
        relationships=("Une core.proyecto con core.personal_investigacion",),
    ),
    "core.propiedad_intelectual_software": TableCatalog(
        name="core.propiedad_intelectual_software",
        label="Patentes y software",
        ui_tabs=("Patentes y marcas",),
        description="Patentes, registros y software con descripcion, pais, fechas y numeros de registro o solicitud.",
        important_columns=(
            "id",
            "tipo",
            "nombre",
            "fecha_concesion",
            "descripcion",
            "empresas_explotadoras",
            "entidades_titulares",
            "num_registro",
            "num_solicitud",
            "fecha_solicitud",
            "pais",
        ),
        relationships=("Personas investigadoras via core.personal_propiedad",),
    ),
    "core.personal_propiedad": TableCatalog(
        name="core.personal_propiedad",
        label="Relacion personas-propiedades",
        ui_tabs=("Patentes y marcas", "Autores"),
        description="Tabla puente entre propiedades intelectuales y personas investigadoras.",
        important_columns=("id_personal", "id_propiedad"),
        relationships=("Une core.propiedad_intelectual_software con core.personal_investigacion",),
    ),
    "core.premio": TableCatalog(
        name="core.premio",
        label="Premios",
        ui_tabs=("Premios",),
        description="Premios y reconocimientos con titulo, ano, convocatoria, categoria y tipo.",
        important_columns=("id", "titulo", "anio", "tipo_premio", "convocatoria", "categoria"),
        relationships=("Personas reconocidas via core.personal_premio",),
    ),
    "core.personal_premio": TableCatalog(
        name="core.personal_premio",
        label="Relacion personas-premios",
        ui_tabs=("Premios", "Autores"),
        description="Tabla puente entre premios y personas investigadoras.",
        important_columns=("id_personal", "id_premio"),
        relationships=("Une core.premio con core.personal_investigacion",),
    ),
    "core.registro_marca": TableCatalog(
        name="core.registro_marca",
        label="Registros de marca",
        ui_tabs=("Patentes y marcas",),
        description="Registros de marca con nombre, fecha, tipo y alcance nacional.",
        important_columns=("id", "fecha", "tipo", "nombre", "marca_nacional"),
        relationships=("Complementa el dominio de patentes y marcas",),
    ),
    "core.proyecto_fin_estudios": TableCatalog(
        name="core.proyecto_fin_estudios",
        label="TFEs",
        ui_tabs=("TFEs",),
        description="Trabajos y proyectos fin de estudios con autor, tutor, director textual heredado, fechas y descripcion.",
        important_columns=("id", "titulo", "tipo_proyecto", "fecha_publicacion", "fecha_defensa", "autor", "tutor", "director", "descripcion"),
        relationships=("Directores relacionados via core.personal_proyecto_fin_estudios",),
    ),
    "core.personal_proyecto_fin_estudios": TableCatalog(
        name="core.personal_proyecto_fin_estudios",
        label="Relacion personas-TFEs dirigidos",
        ui_tabs=("TFEs", "Autores"),
        description="Tabla puente entre TFEs y personal investigador para modelar la direccion academica.",
        important_columns=("id_proyecto_fin_estudios", "id_personal"),
        relationships=("Une core.proyecto_fin_estudios con core.personal_investigacion",),
    ),
    "core.actividad_formacion": TableCatalog(
        name="core.actividad_formacion",
        label="Actividades de formacion",
        ui_tabs=("Divulgacion y formacion",),
        description="Actividades de formacion con titulo, fechas, horas, tipo, entidad acogedora y ubicacion.",
        important_columns=("id", "titulo", "fecha_inicio", "fecha_fin", "horas", "tipo_formacion", "entidad_acogedora", "ubicacion"),
        relationships=("Comparte dominio UI con core.actividad_divulgacion",),
    ),
    "core.actividad_divulgacion": TableCatalog(
        name="core.actividad_divulgacion",
        label="Actividades de divulgacion",
        ui_tabs=("Divulgacion y formacion",),
        description="Acciones de divulgacion con titulo, fecha, tipo, impacto, ambito geografico, entidad organizadora y observaciones.",
        important_columns=("id", "titulo_actividad", "fecha_celebracion", "tipo_actividad", "tipo_impacto", "ambito_geografico", "entidad_organizadora", "observaciones"),
        relationships=("Comparte dominio UI con core.actividad_formacion",),
    ),
}

UI_TAB_TO_TABLES: dict[str, tuple[str, ...]] = {
    "Publicaciones": ("core.publicacion", "core.editorial", "core.personal_publicacion", "core.personal_investigacion"),
    "Autores": (
        "core.personal_investigacion",
        "core.personal_alias",
        "core.personal_duplicate_candidate",
        "core.personal_publicacion",
        "core.personal_proyecto",
        "core.personal_informe",
        "core.personal_propiedad",
        "core.personal_premio",
        "core.personal_proyecto_fin_estudios",
    ),
    "Proyectos": ("core.proyecto", "core.personal_proyecto", "core.personal_investigacion"),
    "Patentes y marcas": (
        "core.propiedad_intelectual_software",
        "core.personal_propiedad",
        "core.personal_investigacion",
        "core.registro_marca",
    ),
    "Informes": ("core.informe", "core.personal_informe", "core.personal_investigacion"),
    "Divulgacion y formacion": ("core.actividad_divulgacion", "core.actividad_formacion"),
    "Premios": ("core.premio", "core.personal_premio", "core.personal_investigacion"),
    "TFEs": ("core.proyecto_fin_estudios", "core.personal_proyecto_fin_estudios", "core.personal_investigacion"),
}

KEYWORD_TO_TABLES: dict[str, tuple[str, ...]] = {
    "publica": ("core.publicacion", "core.personal_publicacion", "core.personal_investigacion", "core.editorial"),
    "autor": ("core.personal_investigacion", "core.personal_publicacion", "core.personal_proyecto", "core.personal_informe", "core.personal_propiedad", "core.personal_premio", "core.personal_proyecto_fin_estudios"),
    "persona": ("core.personal_investigacion", "core.personal_publicacion", "core.personal_proyecto", "core.personal_informe", "core.personal_propiedad", "core.personal_premio", "core.personal_proyecto_fin_estudios"),
    "proyecto": ("core.proyecto", "core.personal_proyecto", "core.personal_investigacion"),
    "financia": ("core.proyecto",),
    "informe": ("core.informe", "core.personal_informe", "core.personal_investigacion"),
    "premio": ("core.premio", "core.personal_premio", "core.personal_investigacion"),
    "patent": ("core.propiedad_intelectual_software", "core.personal_propiedad", "core.personal_investigacion"),
    "marca": ("core.registro_marca", "core.propiedad_intelectual_software"),
    "propiedad": ("core.propiedad_intelectual_software", "core.personal_propiedad", "core.personal_investigacion"),
    "divulg": ("core.actividad_divulgacion",),
    "formaci": ("core.actividad_formacion",),
    "actividad": ("core.actividad_divulgacion", "core.actividad_formacion"),
    "tfe": ("core.proyecto_fin_estudios", "core.personal_proyecto_fin_estudios", "core.personal_investigacion"),
    "tesis": ("core.proyecto_fin_estudios", "core.personal_proyecto_fin_estudios", "core.personal_investigacion"),
}


def allowed_tables() -> set[str]:
    # El validador SQL usa este catalogo como lista blanca de tablas consultables.
    return set(TABLE_CATALOG.keys())


def infer_focus_tables(question: str, active_tab: str | None) -> list[str]:
    # Combina contexto de la pestana activa con palabras clave del usuario para
    # reducir el espacio de tablas que ve el LLM.
    tables: list[str] = []
    seen: set[str] = set()

    def add(table_name: str) -> None:
        if table_name in TABLE_CATALOG and table_name not in seen:
            seen.add(table_name)
            tables.append(table_name)

    if active_tab and active_tab in UI_TAB_TO_TABLES:
        for table_name in UI_TAB_TO_TABLES[active_tab]:
            add(table_name)

    lowered = question.lower()
    for keyword, related_tables in KEYWORD_TO_TABLES.items():
        if keyword in lowered:
            for table_name in related_tables:
                add(table_name)

    if not tables:
        for table_name in (
            "core.publicacion",
            "core.proyecto",
            "core.informe",
            "core.premio",
            "core.actividad_divulgacion",
            "core.actividad_formacion",
            "core.proyecto_fin_estudios",
            "core.personal_investigacion",
        ):
            add(table_name)

    return tables


def render_schema_context(focus_tables: list[str], active_tab: str | None) -> str:
    # Este texto se pasa al LLM para que genere SQL y sintesis con contexto
    # suficiente sin exponer todo el esquema de la BD.
    lines = [
        "Reglas de dominio:",
        "- El esquema permitido es solo core.",
        "- Las tablas deben ir cualificadas como core.nombre_tabla.",
        "- Las correspondencias UI son: Publicaciones->core.publicacion; Autores->core.personal_investigacion; Proyectos->core.proyecto; Patentes y marcas->core.propiedad_intelectual_software + core.registro_marca; Divulgacion y formacion->core.actividad_divulgacion + core.actividad_formacion; Premios->core.premio; TFEs->core.proyecto_fin_estudios.",
    ]
    if active_tab:
        lines.append(f"- Pestana activa actual: {active_tab}. Usala como contexto suave, no como restriccion dura.")
    lines.append("Tablas relevantes para esta pregunta:")
    for table_name in focus_tables:
        catalog = TABLE_CATALOG[table_name]
        lines.append(f"- {catalog.name}: {catalog.description}")
        lines.append(f"  Columnas utiles: {', '.join(catalog.important_columns)}")
        if catalog.relationships:
            lines.append(f"  Relaciones: {'; '.join(catalog.relationships)}")
    return "\n".join(lines)


def build_schema_documents() -> list[dict[str, str]]:
    # Ademas de filas reales, el indice RAG guarda documentos del esquema para
    # que el asistente pueda explicar que representa cada tabla.
    documents: list[dict[str, str]] = []
    for table_name, catalog in TABLE_CATALOG.items():
        documents.append(
            {
                "table": table_name,
                "label": catalog.label,
                "tab": ", ".join(catalog.ui_tabs),
                "snippet": f"{catalog.label}. Columnas clave: {', '.join(catalog.important_columns[:6])}.",
                "content": "\n".join(
                    [
                        f"Tabla: {catalog.name}",
                        f"Etiqueta: {catalog.label}",
                        f"Pestanas UI: {', '.join(catalog.ui_tabs)}",
                        f"Descripcion: {catalog.description}",
                        f"Columnas importantes: {', '.join(catalog.important_columns)}",
                        f"Relaciones clave: {'; '.join(catalog.relationships)}",
                    ]
                ),
            }
        )
    return documents
