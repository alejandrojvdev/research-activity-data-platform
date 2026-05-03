"""Configuración centralizada del ETL."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_AI_INDEX_DIR = PROJECT_ROOT / "data" / "ai_index"


def _env_bool(name: str, default: str = "false") -> bool:
    return os.getenv(name, default).lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    # Se prioriza DATABASE_URL; si no existe se construye desde POSTGRES_* para
    # que funcione igual en local y dentro de Docker Compose.
    db_dsn: str = os.getenv(
        "DATABASE_URL",
        f"postgresql://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}"
        f"@localhost:{os.getenv('POSTGRES_PORT', '5432')}/{os.getenv('POSTGRES_DB')}",
    )
    batch_size: int = int(os.getenv("ETL_BATCH_SIZE", "500"))
    timezone: str = os.getenv("APP_TZ", "UTC")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_chat_model: str = os.getenv("OPENAI_CHAT_MODEL", "gpt-4.1-mini")
    openai_embedding_model: str = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
    ai_index_dir: str = os.getenv("AI_INDEX_DIR", str(DEFAULT_AI_INDEX_DIR))
    ai_auto_reindex_on_upload: bool = _env_bool("AI_AUTO_REINDEX_ON_UPLOAD", "true")
    ai_sql_timeout_ms: int = int(os.getenv("AI_SQL_TIMEOUT_MS", "5000"))
    ai_sql_default_limit: int = int(os.getenv("AI_SQL_DEFAULT_LIMIT", "50"))
    ai_sql_max_limit: int = int(os.getenv("AI_SQL_MAX_LIMIT", "200"))
    ai_retrieval_default_k: int = int(os.getenv("AI_RETRIEVAL_DEFAULT_K", "8"))
    auth_restrict_domains: bool = _env_bool("AUTH_RESTRICT_DOMAINS", "true")
    auth_allowed_domains: str = os.getenv("AUTH_ALLOWED_DOMAINS", "inf.uc3m.es")
    jwt_secret_key: str = os.getenv("JWT_SECRET_KEY", "dev-only-change-me-dev-only-change-me")
    jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    jwt_expire_minutes: int = int(os.getenv("JWT_EXPIRE_MINUTES", "480"))


settings = Settings()
