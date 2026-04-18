from __future__ import annotations

from functools import lru_cache


@lru_cache(maxsize=1)
def get_assistant_service():
    # Se comparte una unica instancia del asistente para reutilizar cliente LLM
    # e indice persistente durante la vida del proceso.
    from app_api.services.assistant.llm import build_llm_client
    from app_api.services.assistant.service import AssistantService
    from app_api.services.assistant.vector_store import build_index

    return AssistantService(
        llm_client=build_llm_client(),
        vector_index=build_index(),
    )
