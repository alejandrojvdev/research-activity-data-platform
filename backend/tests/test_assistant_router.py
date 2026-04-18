from __future__ import annotations

from app_api.routers import assistant as assistant_router
from app_api.services.assistant.schemas import AssistantChatResponse, AssistantSource, AssistantStatusResponse


class FakeAssistantService:
    def chat(self, payload):
        return AssistantChatResponse(
            answer=f"Respuesta para: {payload.messages[-1].content}",
            mode="sql",
            sql_used="SELECT 1",
            sources=[
                AssistantSource(
                    source_type="summary",
                    table="core.publicacion",
                    record_id=None,
                    label="Resultado",
                    snippet='[{"total": 1}]',
                )
            ],
            warnings=[],
            suggested_followups=["Otra pregunta"],
        )

    def reindex(self):
        return AssistantStatusResponse(
            ready=True,
            openai_configured=True,
            chat_model="gpt-4.1-mini",
            embedding_model="text-embedding-3-small",
            index_path="/tmp/index",
            collection_name="research_assistant",
            document_count=12,
            last_indexed_at="2026-04-12T10:00:00Z",
            auto_reindex_on_upload=True,
            indexed_tables=["core.publicacion"],
        )

    def get_status(self):
        return self.reindex()


def test_assistant_chat_endpoint_returns_mocked_response(monkeypatch):
    monkeypatch.setattr(assistant_router, "get_assistant_service", lambda: FakeAssistantService())

    payload = assistant_router.AssistantChatRequest(
        messages=[{"role": "user", "content": "Que autor tiene mas publicaciones?"}],
        active_tab="Publicaciones",
        top_k=4,
    )

    response = assistant_router.assistant_chat(payload)

    assert response.mode == "sql"
    assert response.sql_used == "SELECT 1"
    assert response.sources[0].table == "core.publicacion"
