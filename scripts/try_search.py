"""CLI smoke script to test cross-language vector KB search.

Usage:
    python scripts/try_search.py "meri gaadi ka engine paani se kharab ho gaya"
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.app.kb.vector_store import VectorKnowledgeStore


def main() -> int:
    query = (
        " ".join(sys.argv[1:]).strip()
        if len(sys.argv) > 1
        else "meri gaadi ka engine paani se kharab ho gaya"
    )
    store = VectorKnowledgeStore()
    if not store.load():
        print("Knowledge base index not found. Run `make seed` or `python -m backend.app.kb.ingest` first.")
        return 1

    print(f"Query: {query!r}")
    print(f"Embedding backend: {store.embedding_backend} (model: {store.embed_model})\n")
    hits = store.search(query, top_k=3)
    for rank, hit in enumerate(hits, start=1):
        print(
            f"[{rank}] score={hit['score']:.4f} | doc_id={hit['doc_id']} | "
            f"clause={hit['clause']} | source_language={hit['source_language']}"
        )
        print(f"    Title: {hit['title']}")
        print(f"    Text : {hit['text']}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
