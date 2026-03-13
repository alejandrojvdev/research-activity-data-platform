#!/usr/bin/env python
"""Arranque local de la API FastAPI."""
from __future__ import annotations

from pathlib import Path
import sys

import uvicorn


APP_DIR = Path(__file__).resolve().parents[1]
BACKEND_SRC = APP_DIR / "backend" / "src"
if str(BACKEND_SRC) not in sys.path:
    sys.path.insert(0, str(BACKEND_SRC))


if __name__ == "__main__":
    uvicorn.run("app_api.main:app", host="127.0.0.1", port=8000, reload=True)
