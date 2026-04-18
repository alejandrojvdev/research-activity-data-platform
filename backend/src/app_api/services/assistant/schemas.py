from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


AssistantMode = Literal["sql", "rag", "hybrid"]
AssistantSourceType = Literal["table_row", "schema_doc", "summary"]
AssistantRole = Literal["user", "assistant"]


class AssistantMessage(BaseModel):
    role: AssistantRole
    content: str = Field(min_length=1)


class AssistantChatRequest(BaseModel):
    # El backend recibe el historial de mensajes y la pestana activa para
    # contextualizar la generacion SQL y la recuperacion RAG.
    messages: list[AssistantMessage] = Field(min_length=1)
    active_tab: str | None = None
    top_k: int | None = Field(default=None, ge=1, le=20)


class AssistantSource(BaseModel):
    source_type: AssistantSourceType
    table: str
    record_id: str | None = None
    label: str
    snippet: str


class AssistantChatResponse(BaseModel):
    answer: str
    mode: AssistantMode
    sql_used: str | None = None
    sources: list[AssistantSource] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    suggested_followups: list[str] = Field(default_factory=list)


class AssistantStatusResponse(BaseModel):
    ready: bool
    openai_configured: bool
    chat_model: str
    embedding_model: str
    index_path: str
    collection_name: str
    document_count: int = 0
    last_indexed_at: str | None = None
    auto_reindex_on_upload: bool
    indexed_tables: list[str] = Field(default_factory=list)
