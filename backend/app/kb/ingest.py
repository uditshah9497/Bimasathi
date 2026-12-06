"""Knowledge base ingestion script (25 EN + 4 HI docs -> chunks + embeddings index)."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

import numpy as np

from backend.app.config import get_settings
from backend.app.db.database import db_session, get_db_path, init_schema
from backend.app.logging_utils import get_logger

logger = get_logger(__name__)

CORPUS_EN_PATH = Path(__file__).parent / "corpus_en.json"
CORPUS_HI_PATH = Path(__file__).parent / "corpus_hi.json"

EMBED_DIM = 384

# Cross-language query/text synonym bridge for offline deterministic embeddings
_SYNONYMS: dict[str, list[str]] = {
    "gaadi": ["vehicle", "car", "motor", "gaadi"],
    "gadi": ["vehicle", "car", "motor"],
    "vahan": ["vehicle", "motor"],
    "engine": ["engine", "hydrostatic", "gearbox"],
    "paani": ["water", "waterlogging", "flood", "hydrostatic", "rain"],
    "pani": ["water", "waterlogging", "flood", "hydrostatic"],
    "barish": ["rain", "flood", "water", "waterlogging"],
    "varsad": ["rain", "flood", "water"],
    "kharab": ["damage", "breakdown", "repair", "loss"],
    "accident": ["accident", "collision", "crash", "damage"],
    "takkar": ["collision", "accident", "bumper"],
    "thok": ["collision", "accident"],
    "durghatna": ["accident", "collision"],
    "akasmaat": ["accident", "collision"],
    "chori": ["theft", "burglary"],
    "hospital": ["hospital", "hospitalisation", "cashless", "tpa", "network"],
    "aspataal": ["hospital", "cashless", "tpa"],
    "davakhana": ["hospital", "cashless"],
    "cashless": ["cashless", "pre-authorisation", "tpa", "network"],
    "claim": ["claim", "fnol", "settlement", "status"],
    "status": ["status", "turnaround", "working days", "query_pending"],
    "lapse": ["lapsed", "grace", "expired", "break-in"],
    "lapsed": ["lapsed", "grace", "expired", "break-in"],
    "bandh": ["lapsed", "expired"],
    "renew": ["renewal", "renew", "grace", "ncb", "quote"],
    "renewal": ["renewal", "grace", "ncb", "quote"],
    "navinikaran": ["renewal", "ncb"],
    "surveyor": ["surveyor", "inspection", "slot", "sla"],
    "bima": ["policy", "insurance"],
    "zero": ["zero", "depreciation", "bumper"],
    "dep": ["depreciation", "zero"],
    "ncb": ["ncb", "no-claim", "bonus", "discount"],
    "documents": ["documents", "checklist", "rc", "licence", "fir"],
    "kagaz": ["documents", "checklist", "fir"],
}


def expand_bilingual_tokens(text: str) -> list[str]:
    tokens = re.findall(r"[a-zA-Z0-9\u0900-\u097F\u0A80-\u0AFF-]+", text.lower())
    expanded: list[str] = []
    for tok in tokens:
        expanded.append(tok)
        if tok in _SYNONYMS:
            expanded.extend(_SYNONYMS[tok])
    return expanded


def offline_embed_texts(texts: list[str], dim: int = EMBED_DIM) -> np.ndarray:
    """Deterministic local n-gram + bilingual synonym embedding fallback."""
    mat = np.zeros((len(texts), dim), dtype=np.float32)
    for row_idx, text in enumerate(texts):
        tokens = expand_bilingual_tokens(text)
        for tok in tokens:
            h = int(hashlib.blake2b(tok.encode("utf-8"), digest_size=8).hexdigest(), 16)
            idx = h % dim
            sign = 1.0 if ((h >> 8) & 1) == 0 else -1.0
            mat[row_idx, idx] += sign
            if len(tok) >= 4:
                for i in range(len(tok) - 2):
                    tri = tok[i : i + 3]
                    th = int(hashlib.blake2b(tri.encode("utf-8"), digest_size=4).hexdigest(), 16)
                    mat[row_idx, th % dim] += 0.35
        norm = float(np.linalg.norm(mat[row_idx]))
        if norm > 1e-8:
            mat[row_idx] /= norm
    return mat


def embed_texts_gemini(texts: list[str], model: str) -> np.ndarray:
    from google import genai

    s = get_settings()
    if s.google_genai_use_vertexai:
        client = genai.Client(
            vertexai=True,
            project=s.google_cloud_project,
            location=s.google_cloud_location,
        )
    else:
        client = genai.Client(api_key=s.gemini_api_key)

    vectors: list[list[float]] = []
    batch_size = 32
    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        res = client.models.embed_content(model=model, contents=batch)
        for emb in res.embeddings:
            vectors.append(list(emb.values))
    arr = np.array(vectors, dtype=np.float32)
    norms = np.linalg.norm(arr, axis=1, keepdims=True) + 1e-9
    return arr / norms


def chunk_document(doc: dict[str, Any], max_words: int = 38) -> list[dict[str, Any]]:
    """Split each document into clause-tagged chunks so all clauses are granularly indexed."""
    raw = f"{doc['title']}. {doc['text']}".strip()
    words = raw.split()
    if len(words) <= max_words:
        pieces = [raw]
    else:
        pieces = []
        step = max(20, max_words - 8)
        for i in range(0, len(words), step):
            seg = " ".join(words[i : i + max_words])
            if seg:
                pieces.append(seg)
            if i + max_words >= len(words):
                break

    chunks: list[dict[str, Any]] = []
    for idx, piece in enumerate(pieces, start=1):
        chunks.append(
            {
                "chunk_id": f"{doc['doc_id']}#{idx}",
                "doc_id": doc["doc_id"],
                "clause": doc["clause"],
                "title": doc["title"],
                "category": doc.get("category", "general"),
                "source_language": doc.get("source_language", "en"),
                "text": piece,
            }
        )
    return chunks


def load_all_corpus_docs() -> list[dict[str, Any]]:
    docs: list[dict[str, Any]] = []
    for path in (CORPUS_EN_PATH, CORPUS_HI_PATH):
        if path.exists():
            docs.extend(json.loads(path.read_text(encoding="utf-8")))
    return docs


def ingest_knowledge_base(
    db_path: Path | None = None,
    index_path: Path | None = None,
    chunks_path: Path | None = None,
    force_offline: bool = False,
) -> dict[str, Any]:
    """Ingest English + Hindi synthetic corpus into SQLite kb_docs + numpy vector index."""
    settings = get_settings()
    target_db = get_db_path(db_path)
    target_index = index_path or settings.kb_index
    target_chunks = chunks_path or settings.kb_chunks

    init_schema(target_db)
    docs = load_all_corpus_docs()

    all_chunks: list[dict[str, Any]] = []
    with db_session(target_db) as conn:
        for doc in docs:
            doc_chunks = chunk_document(doc)
            all_chunks.extend(doc_chunks)
            conn.execute(
                """
                INSERT OR REPLACE INTO kb_docs
                (doc_id, title, category, source_language, content, chunks_count, approved, is_synthetic)
                VALUES (?, ?, ?, ?, ?, ?, 1, 1)
                """,
                (
                    doc["doc_id"],
                    doc["title"],
                    doc.get("category", "general"),
                    doc.get("source_language", "en"),
                    doc["text"],
                    len(doc_chunks),
                ),
            )

    texts = [
        f"[{c['clause']}] {c['title']}: {c['text']}" for c in all_chunks
    ]
    backend_used = "offline_multilingual_hash"
    if not force_offline and settings.has_gemini_credentials:
        try:
            vectors = embed_texts_gemini(texts, model=settings.gemini_embed_model)
            backend_used = "gemini_embeddings"
        except Exception as exc:
            logger.warning("Gemini embedding unavailable (%s); using offline fallback.", exc)
            vectors = offline_embed_texts(texts)
    else:
        vectors = offline_embed_texts(texts)

    target_chunks.parent.mkdir(parents=True, exist_ok=True)
    target_index.parent.mkdir(parents=True, exist_ok=True)

    target_chunks.write_text(
        json.dumps(all_chunks, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    np.savez_compressed(
        str(target_index),
        vectors=vectors,
        backend=np.array([backend_used]),
        embed_model=np.array([settings.gemini_embed_model]),
    )

    summary = {
        "documents_ingested": len(docs),
        "chunks_indexed": len(all_chunks),
        "embedding_backend": backend_used,
        "index_path": str(target_index),
        "chunks_path": str(target_chunks),
    }
    logger.info("KB ingestion complete: %s", summary)
    return summary


if __name__ == "__main__":
    res = ingest_knowledge_base()
    print("KB ingest complete:", json.dumps(res))
