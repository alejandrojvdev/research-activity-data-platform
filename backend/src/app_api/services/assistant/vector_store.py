from __future__ import annotations

import json
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import chromadb

from app_api.services.assistant.documents import IndexDocument
from app_api.services.assistant.schemas import AssistantSource
from etl.config import settings


class PersistentAssistantIndex:
    collection_name = "research_assistant"

    def __init__(self, index_dir: str | Path) -> None:
        self.index_dir = Path(index_dir)
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.status_path = self.index_dir / "status.json"
        self._client = chromadb.PersistentClient(path=str(self.index_dir))

    def get_status(self) -> dict[str, Any]:
        # Parte del estado se persiste en JSON para poder consultarlo sin rehacer el índice.
        stored: dict[str, Any] = {}
        if self.status_path.exists():
            stored = json.loads(self.status_path.read_text(encoding="utf-8"))
        stored.setdefault("document_count", self.count())
        stored.setdefault("indexed_tables", [])
        return stored

    def count(self) -> int:
        try:
            collection = self._client.get_collection(self.collection_name)
        except Exception:
            return 0
        return collection.count()

    def is_ready(self) -> bool:
        return self.count() > 0

    def rebuild(self, documents: list[IndexDocument], embeddings: list[list[float]]) -> dict[str, Any]:
        # La reconstrucción borra y vuelve a crear la colección para mantener
        # consistencia entre documentos, embeddings y metadata.
        try:
            self._client.delete_collection(self.collection_name)
        except Exception:
            pass
        collection = self._client.get_or_create_collection(name=self.collection_name, metadata={"hnsw:space": "cosine"})
        batch_size = 100
        for start in range(0, len(documents), batch_size):
            batch_docs = documents[start : start + batch_size]
            batch_embeddings = embeddings[start : start + batch_size]
            collection.add(
                ids=[doc.doc_id for doc in batch_docs],
                documents=[doc.content for doc in batch_docs],
                metadatas=[doc.metadata() for doc in batch_docs],
                embeddings=batch_embeddings,
            )

        status = {
            "document_count": len(documents),
            "last_indexed_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
            "indexed_tables": sorted({doc.table for doc in documents if doc.source_type == "table_row"}),
        }
        self.status_path.write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")
        return status

    def retrieve(
        self,
        *,
        query_embedding: list[float],
        top_k: int,
        active_tab: str | None,
    ) -> list[AssistantSource]:
        if not self.is_ready():
            return []

        # Se recuperan por separado filas reales y documentos de esquema para
        # poder mezclar contexto concreto con contexto conceptual.
        collection = self._client.get_collection(self.collection_name)
        row_results = collection.query(
            query_embeddings=[query_embedding],
            n_results=max(top_k * 2, top_k),
            where={"source_type": "table_row"},
        )
        schema_results = collection.query(
            query_embeddings=[query_embedding],
            n_results=min(3, top_k),
            where={"source_type": "schema_doc"},
        )

        candidates = self._to_ranked_sources(row_results)
        schema_sources = self._to_ranked_sources(schema_results)

        if active_tab:
            # La pestaña activa actúa como sesgo suave, no como filtro duro.
            normalized_active_tab = _normalize_tab(active_tab)
            for candidate in candidates:
                if _normalize_tab(candidate["tab"]) == normalized_active_tab:
                    candidate["score"] += 0.08

        ranked = sorted(candidates, key=lambda item: item["score"], reverse=True)
        selected = ranked[:top_k] + schema_sources[:2]
        deduped: list[AssistantSource] = []
        seen: set[tuple[str, str | None, str]] = set()
        for item in selected:
            key = (item["table"], item["record_id"], item["label"])
            if key in seen:
                continue
            seen.add(key)
            deduped.append(
                AssistantSource(
                    source_type=item["source_type"],
                    table=item["table"],
                    record_id=item["record_id"],
                    label=item["label"],
                    snippet=item["snippet"],
                )
            )
        return deduped

    def _to_ranked_sources(self, result: dict[str, Any]) -> list[dict[str, Any]]:
        metadatas = (result.get("metadatas") or [[]])[0]
        documents = (result.get("documents") or [[]])[0]
        distances = (result.get("distances") or [[]])[0]
        ranked: list[dict[str, Any]] = []
        for metadata, document, distance in zip(metadatas, documents, distances, strict=False):
            metadata = metadata or {}
            ranked.append(
                {
                    "source_type": metadata.get("source_type", "table_row"),
                    "table": metadata.get("table", ""),
                    "record_id": metadata.get("record_id") or None,
                    "label": metadata.get("label", ""),
                    "snippet": metadata.get("snippet") or (document or "")[:320],
                    "tab": metadata.get("tab", ""),
                    "score": 1 / (1 + float(distance or 0.0)),
                }
            )
        return ranked


def build_index() -> PersistentAssistantIndex:
    return PersistentAssistantIndex(settings.ai_index_dir)


def _normalize_tab(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    without_accents = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return " ".join(without_accents.casefold().split())
