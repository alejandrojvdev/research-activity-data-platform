"""Configuración centralizada del ETL."""
from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    db_dsn: str = os.getenv(
        "DATABASE_URL",
        f"postgresql://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}"
        f"@localhost:{os.getenv('POSTGRES_PORT', '5432')}/{os.getenv('POSTGRES_DB')}",
    )
    batch_size: int = int(os.getenv("ETL_BATCH_SIZE", "500"))
    timezone: str = os.getenv("APP_TZ", "UTC")


settings = Settings()
