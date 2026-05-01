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


@dataclass(frozen=True)
class SQLJoinGuide:
    left_table: str
    right_table: str
    condition: str
    purpose: str


TABLE_CATALOG: dict[str, TableCatalog] = {
    "core.personal_investigacion": TableCatalog(
        name="core.personal_investigacion",
        label="Autores / personal investigador",
        ui_tabs=("Autores",),
        description="Catálogo maestro de personas investigadoras que participan en publicaciones, proyectos, informes, premios y propiedades.",
        important_columns=("id", "nombre"),
        relationships=(
            "Se relaciona con publicaciones vía core.personal_publicacion",
            "Se relaciona con proyectos vía core.personal_proyecto",
            "Se relaciona con informes vía core.personal_informe",
            "Se relaciona con propiedades vía core.personal_propiedad",
            "Se relaciona con premios vía core.personal_premio",
            "Se relaciona con dirección de TFEs vía core.personal_proyecto_fin_estudios",
        ),
    ),
    "core.personal_alias": TableCatalog(
        name="core.personal_alias",
        label="Alias de personal",
        ui_tabs=("Autores",),
        description="Alias y variantes de nombre para consolidación de personal investigador.",
        important_columns=("id", "id_personal", "alias_original", "alias_normalizado", "created_at"),
        relationships=("Cada alias apunta a core.personal_investigacion.id",),
    ),
    "core.personal_duplicate_candidate": TableCatalog(
        name="core.personal_duplicate_candidate",
        label="Posibles duplicados de personal",
        ui_tabs=("Autores",),
        description="Tabla analítica con posibles duplicados detectados entre personas investigadoras.",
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
        description="Producción científica. Contiene títulos, tipología, año, revista, descripción y metadatos documentales como DOI, ISBN o NIPO.",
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
            "Autores vía core.personal_publicacion.id_publicacion",
            "Editorial vía core.editorial.id = core.publicacion.editorial_id",
        ),
    ),
    "core.personal_publicacion": TableCatalog(
        name="core.personal_publicacion",
        label="Relación personas-publicaciones",
        ui_tabs=("Publicaciones", "Autores"),
        description="Tabla puente para enlazar cada publicación con una o varias personas investigadoras.",
        important_columns=("id_publicacion", "id_personal"),
        relationships=("Une core.publicacion con core.personal_investigacion",),
    ),
    "core.informe": TableCatalog(
        name="core.informe",
        label="Informes",
        ui_tabs=("Informes",),
        description="Informes de investigación con título, año, fecha de inicio y descripción.",
        important_columns=("id", "titulo_informe", "anio", "fecha_inicio", "descripcion"),
        relationships=("Autores vía core.personal_informe",),
    ),
    "core.personal_informe": TableCatalog(
        name="core.personal_informe",
        label="Relación personas-informes",
        ui_tabs=("Informes", "Autores"),
        description="Tabla puente entre informes y personas investigadoras.",
        important_columns=("id_informe", "id_personal"),
        relationships=("Une core.informe con core.personal_investigacion",),
    ),
    "core.proyecto": TableCatalog(
        name="core.proyecto",
        label="Proyectos",
        ui_tabs=("Proyectos",),
        description="Proyectos de investigación con código, título, entidad financiadora, fechas, financiación y comentarios.",
        important_columns=("codigo", "titulo_proyecto", "entidad_financiadora", "fecha_inicio", "fecha_fin", "financiacion", "comentarios"),
        relationships=("Personas investigadoras vía core.personal_proyecto",),
    ),
    "core.personal_proyecto": TableCatalog(
        name="core.personal_proyecto",
        label="Relación personas-proyectos",
        ui_tabs=("Proyectos", "Autores"),
        description="Tabla puente entre proyectos y personas investigadoras.",
        important_columns=("codigo_proyecto", "id_personal"),
        relationships=("Une core.proyecto con core.personal_investigacion",),
    ),
    "core.propiedad_intelectual_software": TableCatalog(
        name="core.propiedad_intelectual_software",
        label="Patentes y software",
        ui_tabs=("Patentes y marcas",),
        description="Patentes, registros y software con descripción, país, fechas y números de registro o solicitud.",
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
        relationships=("Personas investigadoras vía core.personal_propiedad",),
    ),
    "core.personal_propiedad": TableCatalog(
        name="core.personal_propiedad",
        label="Relación personas-propiedades",
        ui_tabs=("Patentes y marcas", "Autores"),
        description="Tabla puente entre propiedades intelectuales y personas investigadoras.",
        important_columns=("id_personal", "id_propiedad"),
        relationships=("Une core.propiedad_intelectual_software con core.personal_investigacion",),
    ),
    "core.premio": TableCatalog(
        name="core.premio",
        label="Premios",
        ui_tabs=("Premios",),
        description="Premios y reconocimientos con título, año, convocatoria, categoría y tipo.",
        important_columns=("id", "titulo", "anio", "tipo_premio", "convocatoria", "categoria"),
        relationships=("Personas reconocidas vía core.personal_premio",),
    ),
    "core.personal_premio": TableCatalog(
        name="core.personal_premio",
        label="Relación personas-premios",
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
        description="Trabajos y proyectos fin de estudios con autor, tutor, director textual heredado, fechas y descripción.",
        important_columns=("id", "titulo", "tipo_proyecto", "fecha_publicacion", "fecha_defensa", "autor", "tutor", "director", "descripcion"),
        relationships=("Directores relacionados vía core.personal_proyecto_fin_estudios",),
    ),
    "core.personal_proyecto_fin_estudios": TableCatalog(
        name="core.personal_proyecto_fin_estudios",
        label="Relación personas-TFEs dirigidos",
        ui_tabs=("TFEs", "Autores"),
        description="Tabla puente entre TFEs y personal investigador para modelar la dirección académica.",
        important_columns=("id_proyecto_fin_estudios", "id_personal"),
        relationships=("Une core.proyecto_fin_estudios con core.personal_investigacion",),
    ),
    "core.actividad_formacion": TableCatalog(
        name="core.actividad_formacion",
        label="Actividades de formación",
        ui_tabs=("Divulgación y formación",),
        description="Actividades de formación con título, fechas, horas, tipo, entidad acogedora y ubicación.",
        important_columns=("id", "titulo", "fecha_inicio", "fecha_fin", "horas", "tipo_formacion", "entidad_acogedora", "ubicacion"),
        relationships=("Comparte dominio UI con core.actividad_divulgacion",),
    ),
    "core.actividad_divulgacion": TableCatalog(
        name="core.actividad_divulgacion",
        label="Actividades de divulgación",
        ui_tabs=("Divulgación y formación",),
        description="Acciones de divulgación con título, fecha, tipo, impacto, ámbito geográfico, entidad organizadora y observaciones.",
        important_columns=("id", "titulo_actividad", "fecha_celebracion", "tipo_actividad", "tipo_impacto", "ambito_geografico", "entidad_organizadora", "observaciones"),
        relationships=("Comparte dominio UI con core.actividad_formacion",),
    ),
}

SQL_JOIN_GUIDES: tuple[SQLJoinGuide, ...] = (
    SQLJoinGuide(
        "core.publicacion",
        "core.editorial",
        "core.publicacion.editorial_id = core.editorial.id",
        "Añadir el nombre de editorial a publicaciones.",
    ),
    SQLJoinGuide(
        "core.publicacion",
        "core.personal_publicacion",
        "core.publicacion.id = core.personal_publicacion.id_publicacion",
        "Primer tramo para conectar publicaciones con personas autoras.",
    ),
    SQLJoinGuide(
        "core.personal_publicacion",
        "core.personal_investigacion",
        "core.personal_publicacion.id_personal = core.personal_investigacion.id",
        "Segundo tramo para conectar publicaciones con personas autoras.",
    ),
    SQLJoinGuide(
        "core.personal_investigacion",
        "core.personal_alias",
        "core.personal_investigacion.id = core.personal_alias.id_personal",
        "Buscar personas también por alias o variantes de nombre.",
    ),
    SQLJoinGuide(
        "core.personal_investigacion",
        "core.personal_duplicate_candidate",
        "core.personal_investigacion.id IN (core.personal_duplicate_candidate.id_personal_a, core.personal_duplicate_candidate.id_personal_b)",
        "Revisar candidatos de duplicado relacionados con una persona.",
    ),
    SQLJoinGuide(
        "core.informe",
        "core.personal_informe",
        "core.informe.id = core.personal_informe.id_informe",
        "Primer tramo para conectar informes con personas autoras.",
    ),
    SQLJoinGuide(
        "core.personal_informe",
        "core.personal_investigacion",
        "core.personal_informe.id_personal = core.personal_investigacion.id",
        "Segundo tramo para conectar informes con personas autoras.",
    ),
    SQLJoinGuide(
        "core.proyecto",
        "core.personal_proyecto",
        "core.proyecto.codigo = core.personal_proyecto.codigo_proyecto",
        "Primer tramo para conectar proyectos con personas investigadoras.",
    ),
    SQLJoinGuide(
        "core.personal_proyecto",
        "core.personal_investigacion",
        "core.personal_proyecto.id_personal = core.personal_investigacion.id",
        "Segundo tramo para conectar proyectos con personas investigadoras.",
    ),
    SQLJoinGuide(
        "core.propiedad_intelectual_software",
        "core.personal_propiedad",
        "core.propiedad_intelectual_software.id = core.personal_propiedad.id_propiedad",
        "Primer tramo para conectar patentes/software con personas investigadoras.",
    ),
    SQLJoinGuide(
        "core.personal_propiedad",
        "core.personal_investigacion",
        "core.personal_propiedad.id_personal = core.personal_investigacion.id",
        "Segundo tramo para conectar patentes/software con personas investigadoras.",
    ),
    SQLJoinGuide(
        "core.premio",
        "core.personal_premio",
        "core.premio.id = core.personal_premio.id_premio",
        "Primer tramo para conectar premios con personas reconocidas.",
    ),
    SQLJoinGuide(
        "core.personal_premio",
        "core.personal_investigacion",
        "core.personal_premio.id_personal = core.personal_investigacion.id",
        "Segundo tramo para conectar premios con personas reconocidas.",
    ),
    SQLJoinGuide(
        "core.proyecto_fin_estudios",
        "core.personal_proyecto_fin_estudios",
        "core.proyecto_fin_estudios.id = core.personal_proyecto_fin_estudios.id_proyecto_fin_estudios",
        "Primer tramo para conectar TFEs con directores del personal investigador.",
    ),
    SQLJoinGuide(
        "core.personal_proyecto_fin_estudios",
        "core.personal_investigacion",
        "core.personal_proyecto_fin_estudios.id_personal = core.personal_investigacion.id",
        "Segundo tramo para conectar TFEs con directores del personal investigador.",
    ),
)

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
    "Divulgación y formación": ("core.actividad_divulgacion", "core.actividad_formacion"),
    "Divulgacion y formacion": ("core.actividad_divulgacion", "core.actividad_formacion"),
    "Premios": ("core.premio", "core.personal_premio", "core.personal_investigacion"),
    "TFEs": ("core.proyecto_fin_estudios", "core.personal_proyecto_fin_estudios", "core.personal_investigacion"),
}

KEYWORD_TO_TABLES: dict[str, tuple[str, ...]] = {
    "publica": ("core.publicacion", "core.personal_publicacion", "core.personal_investigacion", "core.editorial"),
    "autor": ("core.personal_investigacion", "core.personal_publicacion", "core.personal_proyecto", "core.personal_informe", "core.personal_propiedad", "core.personal_premio", "core.personal_proyecto_fin_estudios"),
    "persona": ("core.personal_investigacion", "core.personal_publicacion", "core.personal_proyecto", "core.personal_informe", "core.personal_propiedad", "core.personal_premio", "core.personal_proyecto_fin_estudios"),
    "investigador": ("core.personal_investigacion", "core.publicacion", "core.personal_publicacion", "core.proyecto", "core.personal_proyecto", "core.informe", "core.personal_informe", "core.propiedad_intelectual_software", "core.personal_propiedad", "core.premio", "core.personal_premio", "core.proyecto_fin_estudios", "core.personal_proyecto_fin_estudios"),
    "contribu": ("core.personal_investigacion", "core.publicacion", "core.personal_publicacion", "core.proyecto", "core.personal_proyecto", "core.informe", "core.personal_informe", "core.propiedad_intelectual_software", "core.personal_propiedad", "core.premio", "core.personal_premio", "core.proyecto_fin_estudios", "core.personal_proyecto_fin_estudios"),
    "productiv": ("core.personal_investigacion", "core.publicacion", "core.personal_publicacion", "core.proyecto", "core.personal_proyecto", "core.informe", "core.personal_informe", "core.propiedad_intelectual_software", "core.personal_propiedad", "core.premio", "core.personal_premio", "core.proyecto_fin_estudios", "core.personal_proyecto_fin_estudios"),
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
    # El validador SQL usa este catálogo como lista blanca de tablas consultables.
    return set(TABLE_CATALOG.keys())


def infer_focus_tables(question: str, active_tab: str | None) -> list[str]:
    # Combina contexto de la pestaña activa con palabras clave del usuario para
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
    # Este texto se pasa al LLM para que genere SQL y síntesis con contexto
    # suficiente sin exponer todo el esquema de la BD.
    lines = [
        "Reglas de dominio:",
        "- El esquema permitido es solo core.",
        "- Las tablas deben ir cualificadas como core.nombre_tabla.",
        "- Las correspondencias UI son: Publicaciones->core.publicacion; Autores->core.personal_investigacion; Proyectos->core.proyecto; Patentes y marcas->core.propiedad_intelectual_software + core.registro_marca; Divulgación y formación->core.actividad_divulgacion + core.actividad_formacion; Premios->core.premio; TFEs->core.proyecto_fin_estudios.",
        "- Para cruzar dominios por autor/persona, usa core.personal_investigacion como nodo central y las tablas puente personal_* correspondientes.",
        "- En agregaciones multi-tabla, usa COUNT(DISTINCT clave_del_dominio) para evitar duplicados producidos por joins N:M.",
        "- Usa LEFT JOIN cuando la pregunta pida incluir elementos sin relación; usa JOIN cuando pida solo elementos relacionados.",
    ]
    if active_tab:
        lines.append(f"- Pestaña activa actual: {active_tab}. Úsala como contexto suave, no como restricción dura.")
    lines.append("Tablas relevantes para esta pregunta:")
    for table_name in focus_tables:
        catalog = TABLE_CATALOG[table_name]
        lines.append(f"- {catalog.name}: {catalog.description}")
        lines.append(f"  Columnas útiles: {', '.join(catalog.important_columns)}")
        if catalog.relationships:
            lines.append(f"  Relaciones: {'; '.join(catalog.relationships)}")
    join_lines = _render_join_guides(focus_tables)
    if join_lines:
        lines.append("Guía SQL de joins permitidos:")
        lines.extend(join_lines)
    lines.append("Ejemplos de rutas multi-join:")
    lines.append(
        "- Publicaciones por autor: core.publicacion -> core.personal_publicacion -> core.personal_investigacion."
    )
    lines.append(
        "- Cruce publicaciones/proyectos por persona: core.publicacion -> core.personal_publicacion -> core.personal_investigacion -> core.personal_proyecto -> core.proyecto."
    )
    lines.append(
        "- Contribuciones completas por persona: agrega por separado publicaciones, proyectos, informes, propiedades, premios y TFEs en CTEs por id_personal y une esos CTEs a core.personal_investigacion."
    )
    return "\n".join(lines)


def _render_join_guides(focus_tables: list[str]) -> list[str]:
    focus = set(focus_tables)
    # Las guías relevantes son las que conectan dos tablas visibles o las que
    # conectan cualquier tabla visible con personal, que actúa como hub del modelo.
    lines: list[str] = []
    for guide in SQL_JOIN_GUIDES:
        directly_relevant = guide.left_table in focus and guide.right_table in focus
        hub_relevant = "core.personal_investigacion" in {guide.left_table, guide.right_table} and (
            guide.left_table in focus or guide.right_table in focus
        )
        if directly_relevant or hub_relevant:
            lines.append(f"- {guide.left_table} JOIN {guide.right_table} ON {guide.condition}. {guide.purpose}")
    return lines


def build_schema_documents() -> list[dict[str, str]]:
    # Además de filas reales, el índice RAG guarda documentos del esquema para
    # que el asistente pueda explicar qué representa cada tabla.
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
                        f"Pestañas UI: {', '.join(catalog.ui_tabs)}",
                        f"Descripción: {catalog.description}",
                        f"Columnas importantes: {', '.join(catalog.important_columns)}",
                        f"Relaciones clave: {'; '.join(catalog.relationships)}",
                    ]
                ),
            }
        )
    return documents
