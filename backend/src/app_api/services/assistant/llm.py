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
            raise AssistantLLMError("OPENAI_API_KEY no esta configurada en el backend.")
        if self._client is None:
            self._client = OpenAI(api_key=self.api_key)
        return self._client

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        # Los embeddings se envian en lotes para reducir latencia y llamadas.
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
        # Aqui el LLM no ejecuta nada: solo propone una consulta que luego pasa
        # por el validador SQL del backend.
        payload = self._chat_json(
            system_message=(
                "Eres un planificador SQL para PostgreSQL. Devuelves SOLO JSON valido. "
                "Genera una consulta de solo lectura para responder la pregunta del usuario usando unicamente tablas del esquema core. "
                "Las tablas reales deben ir siempre cualificadas como core.nombre_tabla. "
                "Solo puedes devolver SELECT o WITH ... SELECT. Nunca escribas comentarios SQL. "
                f"Si la consulta necesita filas detalladas y no lleva LIMIT, anade LIMIT {default_limit}. Nunca superes LIMIT {max_limit}."
            ),
            user_message="\n\n".join(
                [
                    f"Pestana activa: {active_tab or 'sin contexto de pestana'}",
                    f"Pregunta actual: {question}",
                    f"Historial reciente: {json.dumps(conversation[-6:], ensure_ascii=False)}",
                    "Catalogo de esquema relevante:",
                    schema_context,
                    'Responde con {"sql":"..."} y nada mas.',
                ]
            ),
        )
        sql = str(payload.get("sql", "")).strip()
        if not sql:
            raise AssistantLLMError("El modelo no devolvio SQL.")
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
        # documentos recuperados y catalogo del esquema.
        payload = self._chat_json(
            system_message=(
                "Eres un asistente analitico para datos de investigacion. "
                "Responde siempre en espanol. "
                "Solo puedes afirmar lo que este soportado por los resultados SQL, el contexto recuperado y el catalogo del esquema. "
                "Si faltan evidencias, dilo explicitamente. "
                "Da numeros cuando existan, insights cuando esten justificados y menciona fuentes de forma legible."
            ),
            user_message="\n\n".join(
                [
                    f"Modo de trabajo: {mode}",
                    f"Pestana activa: {active_tab or 'sin contexto de pestana'}",
                    f"Pregunta actual: {question}",
                    f"Historial reciente: {json.dumps(conversation[-6:], ensure_ascii=False)}",
                    "Catalogo de esquema:",
                    schema_context,
                    f"SQL usado: {sql_used or 'no aplica'}",
                    f"Filas SQL: {json.dumps(sql_rows[:12], ensure_ascii=False, default=str)}",
                    f"Fuentes recuperadas: {json.dumps(rag_sources[:12], ensure_ascii=False)}",
                    f"Advertencias previas: {json.dumps(warnings, ensure_ascii=False)}",
                    (
                        'Devuelve JSON valido con este formato: '
                        '{"answer":"texto","suggested_followups":["...", "..."],"warnings":["..."]}.'
                    ),
                ]
            ),
        )
        answer = str(payload.get("answer", "")).strip()
        if not answer:
            raise AssistantLLMError("El modelo no devolvio una respuesta final.")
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
            raise AssistantLLMError("El modelo devolvio una respuesta vacia.")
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
