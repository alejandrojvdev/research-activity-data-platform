from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app_api.auth.dependencies import get_current_active_user
from app_api.auth.schemas import UserPublic
from app_api.services.assistant import get_assistant_service
from app_api.services.assistant.errors import AssistantConfigurationError, AssistantLLMError
from app_api.services.assistant.schemas import AssistantChatRequest, AssistantChatResponse, AssistantStatusResponse


router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.post("/chat", response_model=AssistantChatResponse)
def assistant_chat(
    payload: AssistantChatRequest,
    _current_user: UserPublic = Depends(get_current_active_user),
) -> AssistantChatResponse:
    # El router solo traduce errores tecnicos del servicio a errores HTTP.
    service = get_assistant_service()
    try:
        return service.chat(payload)
    except AssistantConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except AssistantLLMError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/reindex", response_model=AssistantStatusResponse)
def assistant_reindex(
    _current_user: UserPublic = Depends(get_current_active_user),
) -> AssistantStatusResponse:
    # Reconstruye el indice semantico a partir del estado actual del esquema core.
    service = get_assistant_service()
    try:
        return service.reindex()
    except AssistantConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except AssistantLLMError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.get("/status", response_model=AssistantStatusResponse)
def assistant_status() -> AssistantStatusResponse:
    # Estado ligero consumido por el drawer del asistente en el frontend.
    service = get_assistant_service()
    return service.get_status()
