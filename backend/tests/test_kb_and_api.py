"""Tests for PII masking, multilingual KB ingestion/search, and dashboard REST endpoints."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.db.seed import seed_database
from backend.app.kb.ingest import ingest_knowledge_base
from backend.app.kb.vector_store import VectorKnowledgeStore
from backend.app.logging_utils import mask_phone, mask_pii_text, mask_policy_number
from backend.app.main import app


def test_pii_masking_helpers() -> None:
    assert mask_phone("+919825011223") == "+91-XXXXXX1223"
    assert mask_policy_number("BS-MOT-2025-1001") == "BS-MOT****01"
    masked = mask_pii_text("Call +91 9825011223 for BS-MOT-2025-1001")
    assert "9825011223" not in masked
    assert "1223" in masked
    assert "BS-MOT-2025-1001" not in masked


def test_kb_ingest_and_hinglish_engine_water_search(tmp_path: Path) -> None:
    db_file = tmp_path / "kb_test.db"
    idx_file = tmp_path / "kb_index.npz"
    chk_file = tmp_path / "kb_chunks.json"

    summary = ingest_knowledge_base(
        db_path=db_file,
        index_path=idx_file,
        chunks_path=chk_file,
        force_offline=True,
    )
    assert summary["documents_ingested"] >= 29
    assert summary["chunks_indexed"] >= 35

    store = VectorKnowledgeStore(index_path=idx_file, chunks_path=chk_file)
    assert store.load() is True

    hits = store.search("meri gaadi ka engine paani se kharab ho gaya", top_k=3)
    assert len(hits) == 3
    doc_ids = {h["doc_id"] for h in hits}
    assert any(d in doc_ids for d in ("DOC-MOT-ADD-02", "DOC-HI-02", "DOC-TKT-HIST-01"))
    assert all("score" in h and "clause" in h and "source_language" in h for h in hits)


def test_dashboard_rest_endpoints(tmp_path: Path, monkeypatch) -> None:
    db_file = tmp_path / "api_test.db"
    idx_file = tmp_path / "api_index.npz"
    chk_file = tmp_path / "api_chunks.json"

    monkeypatch.setenv("DATABASE_PATH", str(db_file))
    monkeypatch.setenv("KB_INDEX_PATH", str(idx_file))
    monkeypatch.setenv("KB_CHUNKS_PATH", str(chk_file))

    from backend.app.config import get_settings
    from backend.app.kb.vector_store import get_vector_store

    get_settings.cache_clear()
    get_vector_store.cache_clear()

    seed_database(db_path=db_file, reset=True)
    ingest_knowledge_base(
        db_path=db_file, index_path=idx_file, chunks_path=chk_file, force_offline=True
    )

    with TestClient(app) as client:
        r_health = client.get("/api/health")
        assert r_health.status_code == 200
        body = r_health.json()
        assert body["status"] == "ok"
        assert body["calls_seeded"] == 200

        r_metrics = client.get("/api/metrics")
        assert r_metrics.status_code == 200
        m = r_metrics.json()
        assert m["total_calls"] == 200
        assert 50 <= m["containment_pct"] <= 100
        assert len(m["language_distribution"]) == 4

        r_calls = client.get("/api/calls?limit=10")
        assert r_calls.status_code == 200
        assert r_calls.json()["count"] == 10

        r_claims = client.get("/api/claims")
        assert r_claims.status_code == 200
        assert r_claims.json()["count"] >= 1

        r_handoffs = client.get("/api/handoffs")
        assert r_handoffs.status_code == 200
        assert r_handoffs.json()["count"] >= 1

        r_search = client.get("/api/kb/search?q=meri+gaadi+ka+engine+paani+se+kharab+ho+gaya")
        assert r_search.status_code == 200
        assert len(r_search.json()["results"]) == 3
