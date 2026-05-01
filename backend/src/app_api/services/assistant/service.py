from __future__ import annotations

import json
import threading
from collections.abc import Iterator
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row

from app_api.services.assistant.catalog import allowed_tables, infer_focus_tables, render_schema_context
from app_api.services.assistant.errors import AssistantConfigurationError, AssistantLLMError
from app_api.services.assistant.indexer import build_assistant_documents
from app_api.services.assistant.llm import OpenAIBackendClient
from app_api.services.assistant.mode_selector import select_assistant_mode
from app_api.services.assistant.schemas import (
    AssistantChatRequest,
    AssistantChatResponse,
    AssistantSource,
    AssistantStatusResponse,
)
from app_api.services.assistant.sql_validator import SQLValidationError, validate_select_sql
from app_api.services.assistant.vector_store import PersistentAssistantIndex
from etl.config import settings


class AssistantService:
    def __init__(
        self,
        *,
        llm_client: OpenAIBackendClient,
        vector_index: PersistentAssistantIndex,
    ) -> None:
        self.llm_client = llm_client
        self.vector_index = vector_index
        self._reindex_lock = threading.Lock()

    @contextmanager
    def _connection(self) -> Iterator[psycopg.Connection]:
        conn = psycopg.connect(settings.db_dsn, row_factory=dict_row, autocommit=True)
        try:
            yield conn
        finally:
            conn.close()

    def bootstrap(self) -> None:
        # En startup solo hace falta garantizar que existe el directorio persistente.
        self.vector_index.index_dir.mkdir(parents=True, exist_ok=True)

    def get_status(self) -> AssistantStatusResponse:
        status = self.vector_index.get_status()
        return AssistantStatusResponse(
            ready=self.vector_index.is_ready(),
            openai_configured=self.llm_client.configured,
            chat_model=self.llm_client.chat_model,
            embedding_model=self.llm_client.embedding_model,
            index_path=str(self.vector_index.index_dir),
            collection_name=self.vector_index.collection_name,
            document_count=int(status.get("document_count", 0)),
            last_indexed_at=status.get("last_indexed_at"),
            auto_reindex_on_upload=settings.ai_auto_reindex_on_upload,
            indexed_tables=list(status.get("indexed_tables", [])),
        )

    def reindex(self) -> AssistantStatusResponse:
        # Reindexar significa: extraer documentos desde core -> calcular embeddings
        # -> reconstruir colección persistente.
        self._ensure_openai_configured()
        with self._reindex_lock:
            with self._connection() as conn:
                documents = build_assistant_documents(conn)
            embeddings = self.llm_client.embed_texts([document.content for document in documents])
            self.vector_index.rebuild(documents, embeddings)
        return self.get_status()

    def chat(self, payload: AssistantChatRequest) -> AssistantChatResponse:
        self._ensure_openai_configured()
        question = self._latest_user_message(payload)
        # El modo condiciona si se intenta SQL, RAG o ambos.
        mode = select_assistant_mode(question)
        top_k = payload.top_k or settings.ai_retrieval_default_k
        focus_tables = infer_focus_tables(question, payload.active_tab)
        schema_context = render_schema_context(focus_tables, payload.active_tab)
        warnings: list[str] = []
        sql_used: str | None = None
        sql_rows: list[dict] = []
        sql_sources: list[AssistantSource] = []

        conversation = [message.model_dump() for message in payload.messages]

        if mode in {"sql", "hybrid"}:
            try:
                sql_generation = self.llm_client.generate_sql(
                    question=question,
                    conversation=conversation,
                    active_tab=payload.active_tab,
                    schema_context=schema_context,
                    default_limit=settings.ai_sql_default_limit,
                    max_limit=settings.ai_sql_max_limit,
                )
                try:
                    validated_sql = validate_select_sql(
                        sql_generation.sql,
                        allowed_tables=allowed_tables(),
                        default_limit=settings.ai_sql_default_limit,
                        max_limit=settings.ai_sql_max_limit,
                    )
                    sql_rows = self._execute_sql(validated_sql.sql)
                except (SQLValidationError, psycopg.Error) as first_exc:
                    repair_generation = self.llm_client.repair_sql(
                        question=question,
                        conversation=conversation,
                        active_tab=payload.active_tab,
                        schema_context=schema_context,
                        failed_sql=sql_generation.sql,
                        error_message=str(first_exc),
                        default_limit=settings.ai_sql_default_limit,
                        max_limit=settings.ai_sql_max_limit,
                    )
                    validated_sql = validate_select_sql(
                        repair_generation.sql,
                        allowed_tables=allowed_tables(),
                        default_limit=settings.ai_sql_default_limit,
                        max_limit=settings.ai_sql_max_limit,
                    )
                    sql_rows = self._execute_sql(validated_sql.sql)
                    warnings.append("La primera consulta SQL generada falló y se corrigió automáticamente.")
                sql_used = validated_sql.sql
                sql_sources = [
                    AssistantSource(
                        source_type="summary",
                        table=", ".join(validated_sql.referenced_tables),
                        record_id=None,
                        label="Resultado de consulta SQL",
                        snippet=json.dumps(sql_rows[:8], ensure_ascii=False, default=str),
                    )
                ]
            except (AssistantLLMError, SQLValidationError, psycopg.Error) as exc:
                # Un fallo SQL no invalida toda la respuesta si el indice RAG puede responder.
                warnings.append(f"No se pudo completar la parte SQL: {exc}")
                if mode == "sql" and self.vector_index.is_ready():
                    mode = "rag"

        rag_sources: list[AssistantSource] = []
        if mode in {"rag", "hybrid"}:
            if self.vector_index.is_ready():
                try:
                    query_embedding = self.llm_client.embed_texts([question])[0]
                    rag_sources = self.vector_index.retrieve(
                        query_embedding=query_embedding,
                        top_k=top_k,
                        active_tab=payload.active_tab,
                    )
                except AssistantLLMError as exc:
                    warnings.append(f"No se pudo recuperar contexto semántico: {exc}")
            else:
                warnings.append("El índice semántico aún no está construido. Ejecuta /api/assistant/reindex.")

        if not sql_rows and not rag_sources:
            # Sin evidencia no se inventa respuesta; se devuelve fallo controlado.
            return AssistantChatResponse(
                answer=(
                    "No tengo evidencia suficiente para responder con fiabilidad porque no hay resultados SQL válidos "
                    "ni contexto recuperado del índice."
                ),
                mode=mode,
                sql_used=sql_used,
                sources=sql_sources,
                warnings=warnings,
                suggested_followups=[
                    "Reindexa el asistente y vuelve a intentarlo",
                    "Formula la pregunta indicando una tabla o dominio concreto",
                ],
            )

        synthesis = self.llm_client.synthesize_answer(
            question=question,
            conversation=conversation,
            active_tab=payload.active_tab,
            mode=mode,
            sql_used=sql_used,
            sql_rows=sql_rows,
            rag_sources=[source.model_dump() for source in rag_sources],
            schema_context=schema_context,
            warnings=warnings,
        )

        return AssistantChatResponse(
            answer=synthesis.answer,
            mode=mode,
            sql_used=sql_used,
            sources=(rag_sources + sql_sources)[:12],
            warnings=warnings + synthesis.warnings,
            suggested_followups=synthesis.suggested_followups,
        )

    def _execute_sql(self, sql: str) -> list[dict]:
        # El timeout es local a la transacción para limitar consultas generadas por el asistente.
        with self._connection() as conn:
            with conn.transaction():
                conn.execute(f"SET LOCAL statement_timeout = '{settings.ai_sql_timeout_ms}ms'")
                cur = conn.execute(sql)
                rows = cur.fetchall()
        return [dict(row) for row in rows]

    def _ensure_openai_configured(self) -> None:
        if not self.llm_client.configured:
            raise AssistantConfigurationError("Configura OPENAI_API_KEY en el backend para usar el asistente.")

    @staticmethod
    def _latest_user_message(payload: AssistantChatRequest) -> str:
        # La última pregunta del usuario es el disparador real de cada respuesta.
        for message in reversed(payload.messages):
            if message.role == "user":
                return message.content.strip()
        raise AssistantConfigurationError("La conversación no incluye mensajes del usuario.")
