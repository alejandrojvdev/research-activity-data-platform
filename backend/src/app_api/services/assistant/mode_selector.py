from __future__ import annotations

import re

from app_api.services.assistant.schemas import AssistantMode


SQL_PATTERNS = (
    r"\bcu[aá]nt",
    r"\btotal(?:es)?\b",
    r"\btop\b",
    r"\branking\b",
    r"\bm[aá]s\b",
    r"\bmenos\b",
    r"\bpromedio\b",
    r"\bmedia\b",
    r"\bcompar",
    r"\bevoluci",
    r"\btendenc",
    r"\bpor a[nñ]o\b",
    r"\bactivos?\b",
    r"\bfinanci",
    r"\bfiltra",
    r"\bmuestr",
    r"\blist",
)

RAG_PATTERNS = (
    r"\bresume\b",
    r"\bresumen\b",
    r"\bmencion",
    r"\bhabla",
    r"\brelacionad",
    r"\btema",
    r"\bobservacion",
    r"\bcomentari",
    r"\bdescripcion",
    r"\bregistro",
    r"\bdocument",
    r"\baccesibilidad\b",
)

HYBRID_PATTERNS = (
    r"\binsight",
    r"\binsights\b",
    r"\bobservas\b",
    r"\brelevantes\b",
    r"\bpanorama\b",
    r"\bentre\b",
)


def select_assistant_mode(question: str) -> AssistantMode:
    # Heuristica ligera: decide si la pregunta pide agregacion SQL, recuperacion
    # semantica o una combinacion de ambas.
    lowered = question.strip().lower()
    has_sql = any(re.search(pattern, lowered) for pattern in SQL_PATTERNS)
    has_rag = any(re.search(pattern, lowered) for pattern in RAG_PATTERNS)
    has_hybrid_hint = any(re.search(pattern, lowered) for pattern in HYBRID_PATTERNS)

    if has_hybrid_hint or (has_sql and has_rag):
        return "hybrid"
    if has_sql:
        return "sql"
    if has_rag:
        return "rag"
    return "hybrid"
