"""Punto de entrada FastAPI."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app_api.auth.models import ensure_auth_tables
from app_api.auth.router import router as auth_router
from app_api.db import ensure_dashboard_indexes
from app_api.routers import assistant, authors, health, insights, publications, uploads
from app_api.services.assistant import get_assistant_service


app = FastAPI(
    title="UC3M Research Data API",
    version="0.1.0",
    description="API para visualizacion web y carga de datos sobre el esquema core.",
)

# En local el frontend de Vite ataca a la API desde otro origen/puerto.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Cada router expone una capacidad de la plataforma: salud, dashboard,
# mantenimiento de autores, uploads y asistente.
app.include_router(health.router)
app.include_router(auth_router)
app.include_router(assistant.router, prefix="/api")
app.include_router(authors.router, prefix="/api")
app.include_router(publications.router, prefix="/api")
app.include_router(insights.router, prefix="/api")
app.include_router(uploads.router, prefix="/api")


@app.on_event("startup")
def startup() -> None:
    # El arranque deja preparada la BD para el dashboard y crea el
    # directorio persistente del indice semantico del asistente.
    ensure_auth_tables()
    ensure_dashboard_indexes()
    get_assistant_service().bootstrap()
