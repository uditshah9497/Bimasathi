"""Numpy cosine-similarity vector store with cross-language query support."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

from backend.app.config import get_settings
from backend.app.kb.ingest import (
    embed_texts_gemini,
    expand_bilingual_tokens,
    offline_embed_texts,
)
from backend.app.logging_utils import get_logger

logger = get_logger(__name__)


class VectorKnowledgeStore:
    def __init__(
        self,
        index_path: Path | None = None,
        chunks_path: Path | None = None,
    ):
        s = get_settings()
        self.index_path = index_path or s.kb_index
        self.chunks_path = chunks_path or s.kb_chunks
        self.chunks: list[dict[str, Any]] = []
        self.vectors: np.ndarray | None = None
        self.embedding_backend: str = "unloaded"
        self.embed_model: str = s.gemini_embed_model

    def load(self) -> bool:
        if not self.chunks_path.exists() or not self.index_path.exists():
            return False
        self.chunks = json.loads(self.chunks_path.read_text(encoding="utf-8"))
        data = np.load(str(self.index_path), allow_pickle=False)
        self.vectors = data["vectors"].astype(np.float32)
        if "backend" in data:
            self.embedding_backend = str(data["backend"][0])
        else:
            self.embedding_backend = "offline_multilingual_hash"
        if "embed_model" in data:
            self.embed_model = str(data["embed_model"][0])
        return True

    def add_document_live(
        self,
        doc_id: str,
        clause: str,
        title: str,
        category: str,
        source_language: str,
        text: str,
    ) -> int:
        """Append a newly approved KB entry to the in-memory & on-disk index."""
        if not self.chunks:
            self.load()
        chunk = {
            "chunk_id": f"{doc_id}#1",
            "doc_id": doc_id,
            "clause": clause,
            "title": title,
            "category": category,
            "source_language": source_language,
            "text": f"{title}. {text}".strip(),
        }
        s = get_settings()
        formatted = f"[{clause}] {title}: {chunk['text']}"
        if self.embedding_backend == "gemini_embeddings" and s.has_gemini_credentials:
            try:
                vec = embed_texts_gemini([formatted], model=self.embed_model)
            except Exception:
                vec = offline_embed_texts([formatted])
        else:
            dim = self.vectors.shape[1] if self.vectors is not None and self.vectors.ndim == 2 else 384
            vec = offline_embed_texts([formatted], dim=dim)

        self.chunks.append(chunk)
        self.vectors = (
            vec if self.vectors is None else np.vstack([self.vectors, vec])
        )
        self.chunks_path.write_text(
            json.dumps(self.chunks, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        np.savez_compressed(
            str(self.index_path),
            vectors=self.vectors,
            backend=np.array([self.embedding_backend]),
            embed_model=np.array([self.embed_model]),
        )
        return len(self.chunks)

    def search(self, query: str, top_k: int = 3) -> list[dict[str, Any]]:
        if not self.chunks:
            self.load()
        if not self.chunks or self.vectors is None or len(self.vectors) == 0:
            return []

        s = get_settings()
        if self.embedding_backend == "gemini_embeddings" and s.has_gemini_credentials:
            try:
                q_vec = embed_texts_gemini([query], model=self.embed_model)[0]
            except Exception:
                q_vec = offline_embed_texts([query], dim=self.vectors.shape[1])[0]
        else:
            q_vec = offline_embed_texts([query], dim=self.vectors.shape[1])[0]

        q_norm = q_vec / (np.linalg.norm(q_vec) + 1e-9)
        v_norm = self.vectors / (
            np.linalg.norm(self.vectors, axis=1, keepdims=True) + 1e-9
        )
        cos_scores = v_norm @ q_norm

        # Mild lexical + bilingual synonym boost so exact clauses rank cleanly
        q_tokens = set(expand_bilingual_tokens(query))
        blended: list[tuple[float, int]] = []
        for idx, ch in enumerate(self.chunks):
            c_tokens = set(
                expand_bilingual_tokens(f"{ch.get('title', '')} {ch.get('text', '')}")
            )
            overlap = len(q_tokens & c_tokens) / max(len(q_tokens), 1)
            score = float(cos_scores[idx]) * 0.65 + overlap * 0.35
            blended.append((score, idx))

        blended.sort(key=lambda item: item[0], reverse=True)
        seen_docs: set[str] = set()
        results: list[dict[str, Any]] = []
        for score, idx in blended:
            ch = self.chunks[idx]
            if ch["doc_id"] in seen_docs:
                continue
            seen_docs.add(ch["doc_id"])
            results.append(
                {
                    "doc_id": ch["doc_id"],
                    "clause": ch["clause"],
                    "title": ch["title"],
                    "category": ch.get("category", "general"),
                    "text": ch["text"],
                    "score": round(float(score), 4),
                    "source_language": ch.get("source_language", "en"),
                }
            )
            if len(results) >= top_k:
                break
        return results


@lru_cache(maxsize=1)
def get_vector_store() -> VectorKnowledgeStore:
    store = VectorKnowledgeStore()
    store.load()
    return store
