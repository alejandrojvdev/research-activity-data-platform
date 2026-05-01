from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from openai import OpenAI

from app_api.services.assistant.errors import AssistantLLMError
from app_api.services.assistant.schemas import AssistantMode
from etl.config import settings


@dataclass(frozen=True)
class SQLGenerationResult:
    sql: str


@dataclass(frozen=True)
class AnswerSynthesisResult:
    answer: str
    suggested_followups: list[str]
    warnings: list[str]


class OpenAIBackendClient:
    def __init__(
        self,
        *,
        api_key: str,
        chat_model: str,
        embedding_model: str,
    ) -> None:
        self.api_key = api_key
        self.chat_model = chat_model
        self.embedding_model = embedding_model
        self._client: OpenAI | None = None

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    def _get_client(self) -> OpenAI:
        if not self.configured:
            raise AssistantLLMError("OPENAI_API_KEY no está configurada en el backend.")
        if self._client is None:
            self._client = OpenAI(api_key=self.api_key)
        return self._client

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        # Los embeddings se envían en lotes para reducir latencia y llamadas.
        client = self._get_client()
        vectors: list[list[float]] = []
        batch_size = 64
        for start in range(0, len(texts), batch_size):
            batch = texts[start : start + batch_size]
            response = client.embeddings.create(model=self.embedding_model, input=batch)
            vectors.extend([list(item.embedding) for item in response.data])
        return vectors

    def generate_sql(
        self,
        *,
        question: str,
        conversation: list[dict[str, str]],
        active_tab: str | None,
        schema_context: str,
        default_limit: int,
        max_limit: int,
    ) -> SQLGenerationResult:
        # Aquí el LLM no ejecuta nada: solo propone una consulta que luego pasa
        # por el validador SQL del backend.
        payload = self._chat_json(
            system_message=(
                "Eres un planificador experto Text-to-SQL para PostgreSQL. Devuelves SOLO JSON válido. "
                "Genera una consulta de solo lectura para responder exactamente la pregunta del usuario usando únicamente tablas del esquema core. "
                "Las tablas reales deben ir siempre cualificadas como core.nombre_tabla, incluso si usas alias. "
                "Puedes usar joins, subconsultas, agregaciones, ventanas y CTEs, pero solo SELECT o WITH ... SELECT. "
                "Nunca escribas comentarios SQL ni explicaciones fuera del JSON. "
                "Antes de decidir la consulta, sigue internamente esta estrategia: identifica entidades, elige las tablas puente, construye la ruta de joins, evita joins cartesianos y controla duplicados. "
                "Para relaciones N:M usa las tablas puente personal_* y COUNT(DISTINCT ...) cuando agregues entidades de dominio. "
                "Usa ILIKE para búsquedas textuales parciales. Usa COALESCE solo cuando mejore la legibilidad del resultado. "
                f"Si la consulta devuelve filas detalladas y no lleva LIMIT, añade LIMIT {default_limit}. Nunca superes LIMIT {max_limit}."
            ),
            user_message="\n\n".join(
                [
                    f"Pestaña activa: {active_tab or 'sin contexto de pestaña'}",
                    f"Pregunta actual: {question}",
                    f"Historial reciente: {json.dumps(conversation[-6:], ensure_ascii=False)}",
                    "Catálogo de esquema relevante:",
                    schema_context,
                    'Responde con {"sql":"..."} y nada más.',
                ]
            ),
        )
        sql = str(payload.get("sql", "")).strip()
        if not sql:
            raise AssistantLLMError("El modelo no devolvió SQL.")
        return SQLGenerationResult(sql=sql)

    def repair_sql(
        self,
        *,
        question: str,
        conversation: list[dict[str, str]],
        active_tab: str | None,
        schema_context: str,
        failed_sql: str,
        error_message: str,
        default_limit: int,
        max_limit: int,
    ) -> SQLGenerationResult:
        # Segundo intento acotado: el modelo ve el SQL fallido y el error real,
        # pero sigue limitado por el mismo contrato de solo lectura.
        payload = self._chat_json(
            system_message=(
                "Eres un corrector Text-to-SQL para PostgreSQL. Devuelves SOLO JSON válido. "
                "Corrige la consulta fallida manteniendo la intención de la pregunta. "
                "Usa únicamente tablas permitidas del esquema core y nombres cualificados core.nombre_tabla. "
                "Puedes reescribirla por completo con CTEs y joins si es necesario. "
                "Solo puedes devolver SELECT o WITH ... SELECT. Nunca escribas comentarios SQL. "
                "Evita joins cartesianos y usa las condiciones exactas de la guía SQL de joins. "
                f"Si la consulta devuelve filas detalladas y no lleva LIMIT, añade LIMIT {default_limit}. Nunca superes LIMIT {max_limit}."
            ),
            user_message="\n\n".join(
                [
                    f"Pestaña activa: {active_tab or 'sin contexto de pestaña'}",
                    f"Pregunta actual: {question}",
                    f"Historial reciente: {json.dumps(conversation[-6:], ensure_ascii=False)}",
                    "Catálogo de esquema relevante:",
                    schema_context,
                    f"SQL fallido: {failed_sql}",
                    f"Error recibido: {error_message}",
                    'Responde con {"sql":"..."} y nada más.',
                ]
            ),
        )
        sql = str(payload.get("sql", "")).strip()
        if not sql:
            raise AssistantLLMError("El modelo no devolvió SQL corregido.")
        return SQLGenerationResult(sql=sql)

    def synthesize_answer(
        self,
        *,
        question: str,
        conversation: list[dict[str, str]],
        active_tab: str | None,
        mode: AssistantMode,
        sql_used: str | None,
        sql_rows: list[dict[str, Any]],
        rag_sources: list[dict[str, str]],
        schema_context: str,
        warnings: list[str],
    ) -> AnswerSynthesisResult:
        # La respuesta final solo se apoya en evidencia estructurada: SQL,
        # documentos recuperados y catálogo del esquema.
        payload = self._chat_json(
            system_message=(
                "Eres un asistente analítico para datos de investigación. "
                "Responde siempre en español. "
                "Solo puedes afirmar lo que esté soportado por los resultados SQL, el contexto recuperado y el catálogo del esquema. "
                "Si faltan evidencias, dilo explícitamente. "
                "Da números cuando existan, insights cuando estén justificados y menciona fuentes de forma legible."
            ),
            user_message="\n\n".join(
                [
                    f"Modo de trabajo: {mode}",
                    f"Pestaña activa: {active_tab or 'sin contexto de pestaña'}",
                    f"Pregunta actual: {question}",
                    f"Historial reciente: {json.dumps(conversation[-6:], ensure_ascii=False)}",
                    "Catálogo de esquema:",
                    schema_context,
                    f"SQL usado: {sql_used or 'no aplica'}",
                    f"Filas SQL: {json.dumps(sql_rows[:12], ensure_ascii=False, default=str)}",
                    f"Fuentes recuperadas: {json.dumps(rag_sources[:12], ensure_ascii=False)}",
                    f"Advertencias previas: {json.dumps(warnings, ensure_ascii=False)}",
                    (
                        'Devuelve JSON válido con este formato: '
                        '{"answer":"texto","suggested_followups":["...", "..."],"warnings":["..."]}.'
                    ),
                ]
            ),
        )
        answer = str(payload.get("answer", "")).strip()
        if not answer:
            raise AssistantLLMError("El modelo no devolvió una respuesta final.")
        suggested = [str(item).strip() for item in payload.get("suggested_followups", []) if str(item).strip()]
        extra_warnings = [str(item).strip() for item in payload.get("warnings", []) if str(item).strip()]
        return AnswerSynthesisResult(answer=answer, suggested_followups=suggested[:4], warnings=extra_warnings)

    def _chat_json(self, *, system_message: str, user_message: str) -> dict[str, Any]:
        # Se fuerza salida JSON para simplificar parseo y control del contrato.
        client = self._get_client()
        response = client.chat.completions.create(
            model=self.chat_model,
            temperature=0.1,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_message},
                {"role": "user", "content": user_message},
            ],
        )
        content = response.choices[0].message.content
        if not content:
            raise AssistantLLMError("El modelo devolvió una respuesta vacía.")
        try:
            return json.loads(content)
        except json.JSONDecodeError as exc:
            raise AssistantLLMError("No se pudo interpretar la salida JSON del modelo.") from exc


def build_llm_client() -> OpenAIBackendClient:
    return OpenAIBackendClient(
        api_key=settings.openai_api_key,
        chat_model=settings.openai_chat_model,
        embedding_model=settings.openai_embedding_model,
    )
