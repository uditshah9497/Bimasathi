"""REST API endpoints for dashboard, health, KB admin, handoffs, audit, insights, replay, evals."""

from __future__ import annotations

import json
import re
import statistics
import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from backend.app.config import get_settings
from backend.app.db.database import db_session
from backend.app.db.seed import seed_database
from backend.app.kb.eval_runner import load_golden_cases, run_evals
from backend.app.kb.ingest import ingest_knowledge_base
from backend.app.kb.vector_store import get_vector_store
from backend.app.live.replay import get_latest_replay
from backend.app.logging_utils import mask_phone, mask_policy_number

router = APIRouter(prefix="/api", tags=["dashboard"])


class PricingUpdate(BaseModel):
    price_live_text_input_per_1m: float | None = None
    price_live_audio_input_per_1m: float | None = None
    price_live_text_output_per_1m: float | None = None
    price_live_audio_output_per_1m: float | None = None
    usd_to_inr: float | None = None
    human_agent_cost_per_call_inr: float | None = None


class KbDocCreate(BaseModel):
    title: str
    category: str = "operations"
    source_language: str = "en"
    clause: str | None = None
    text: str


class CustomerCreate(BaseModel):
    full_name: str
    phone: str
    dob_year: int
    city: str
    state: str
    preferred_language: str = "hinglish"
    email: str | None = None


class PolicyCreate(BaseModel):
    customer_id: str
    product_type: str  # motor | health | two_wheeler
    plan_name: str
    sum_insured_inr: float
    annual_premium_inr: float
    renewal_date: str  # YYYY-MM-DD
    vehicle_reg: str | None = None
    vehicle_model: str | None = None
    ncb_percent: int = 0
    addons: list[str] = []


@router.post("/customers")
def create_customer(body: CustomerCreate) -> dict[str, Any]:
    """Create a new customer and return their customer_id."""
    allowed_langs = {"hinglish", "hindi", "english", "gujarati", "marathi", "tamil"}
    lang = body.preferred_language if body.preferred_language in allowed_langs else "hinglish"

    customer_id = f"CUST-{uuid.uuid4().hex[:6].upper()}"
    otp_code = str(uuid.uuid4().int)[:4]

    with db_session() as conn:
        # Check if phone already registered
        existing = conn.execute(
            "SELECT customer_id, full_name FROM customers WHERE phone = ?",
            (body.phone.strip(),),
        ).fetchone()
        if existing:
            raise HTTPException(
                status_code=400,
                detail=f"Phone {body.phone} already registered to customer {existing['customer_id']} ({existing['full_name']})",
            )
        conn.execute(
            """
            INSERT INTO customers
            (customer_id, full_name, phone, email, dob_year, otp_code, city, state, preferred_language, is_synthetic)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (
                customer_id,
                body.full_name.strip(),
                body.phone.strip(),
                body.email.strip() if body.email else None,
                body.dob_year,
                otp_code,
                body.city.strip(),
                body.state.strip(),
                lang,
            ),
        )
    return {
        "ok": True,
        "customer_id": customer_id,
        "full_name": body.full_name.strip(),
        "city": body.city,
        "preferred_language": lang,
    }


@router.post("/policies")
def create_policy(body: PolicyCreate) -> dict[str, Any]:
    """Create a new policy under an existing customer."""
    allowed_types = {"motor", "health", "two_wheeler"}
    if body.product_type not in allowed_types:
        raise HTTPException(status_code=400, detail=f"product_type must be one of {allowed_types}")

    with db_session() as conn:
        cust = conn.execute(
            "SELECT customer_id FROM customers WHERE customer_id = ?",
            (body.customer_id,),
        ).fetchone()
        if not cust:
            raise HTTPException(status_code=404, detail=f"Customer {body.customer_id} not found")

    # Build a short, memorable policy number
    type_code = {"motor": "MOT", "health": "HLT", "two_wheeler": "TW"}[body.product_type]
    year = body.renewal_date[:4] if body.renewal_date else "2026"
    short_id = str(uuid.uuid4().int)[:4]
    policy_number = f"{type_code}-{year}-{short_id}"

    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO policies
            (policy_number, customer_id, product_type, plan_name, status, vehicle_reg, vehicle_model,
             sum_insured_inr, annual_premium_inr, ncb_percent, addons_json, clauses_json,
             renewal_date, grace_period_end, is_synthetic)
            VALUES (?, ?, ?, ?, 'active', ?, ?, ?, ?, ?, ?, '[]', ?, NULL, 0)
            """,
            (
                policy_number,
                body.customer_id,
                body.product_type,
                body.plan_name.strip(),
                body.vehicle_reg.strip() if body.vehicle_reg else None,
                body.vehicle_model.strip() if body.vehicle_model else None,
                body.sum_insured_inr,
                body.annual_premium_inr,
                body.ncb_percent,
                json.dumps(body.addons),
                body.renewal_date,
            ),
        )
    return {
        "ok": True,
        "policy_number": policy_number,
        "customer_id": body.customer_id,
        "product_type": body.product_type,
        "status": "active",
        "sum_insured_inr": body.sum_insured_inr,
        "renewal_date": body.renewal_date,
    }


class KbVoiceCaptureRequest(BaseModel):
    transcript: str
    language: str = "hinglish"


class ManualHandoffRequest(BaseModel):
    call_id: str = "CALL-OPS-MANUAL"
    customer_id: str | None = None
    policy_number: str | None = None
    reason: str = "Caller/Operator requested Transfer to Human"
    urgency: str = "high"
    ai_summary: str | None = None


@router.get("/health")
def health() -> dict[str, Any]:
    settings = get_settings()
    store = get_vector_store()
    db_ok = False
    calls_count = 0
    try:
        with db_session() as conn:
            calls_count = conn.execute("SELECT COUNT(*) FROM calls").fetchone()[0]
            db_ok = True
    except Exception:
        db_ok = False

    return {
        "status": "ok",
        "service": "bima-saathi-api",
        "db_connected": db_ok,
        "calls_seeded": calls_count,
        "kb_chunks_loaded": len(store.chunks),
        "kb_embedding_backend": store.embedding_backend,
        "gemini_configured": settings.has_gemini_credentials,
        "live_model": settings.gemini_live_model,
        "text_model": settings.gemini_text_model,
        "embed_model": settings.gemini_embed_model,
        "synthetic_mock_data": True,
    }


@router.get("/health/full")
async def full_health_check() -> dict[str, Any]:
    base = health()
    gemini_ping_ok = False
    gemini_ping_ms: float | None = None
    gemini_detail = "GEMINI_API_KEY not configured (Replay & offline fallback available)"

    settings = get_settings()
    if settings.has_gemini_credentials:
        import time
        from google import genai

        t0 = time.perf_counter()
        try:
            client = (
                genai.Client(
                    vertexai=True,
                    project=settings.google_cloud_project,
                    location=settings.google_cloud_location,
                )
                if settings.google_genai_use_vertexai
                else genai.Client(api_key=settings.gemini_api_key)
            )
            resp = await client.aio.models.generate_content(
                model=settings.gemini_text_model,
                contents="Reply with OK.",
            )
            gemini_ping_ms = round((time.perf_counter() - t0) * 1000, 1)
            gemini_ping_ok = bool(resp.text)
            gemini_detail = f"Live API reachable ({gemini_ping_ms} ms)"
        except Exception as exc:
            gemini_detail = f"Ping failed: {exc}"

    return {
        **base,
        "gemini_reachable": gemini_ping_ok,
        "gemini_ping_ms": gemini_ping_ms,
        "gemini_detail": gemini_detail,
    }


@router.get("/calls")
def list_calls(limit: int = Query(default=50, ge=1, le=250)) -> dict[str, Any]:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT c.*, cu.full_name AS customer_name, cu.city
            FROM calls c
            LEFT JOIN customers cu ON cu.customer_id = c.customer_id
            ORDER BY c.started_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    items = []
    for r in rows:
        d = dict(r)
        d["policy_number_masked"] = mask_policy_number(d.get("policy_number"))
        items.append(d)
    return {"items": items, "count": len(items), "is_synthetic": True}


@router.get("/calls/{call_id}")
def get_call_detail(call_id: str) -> dict[str, Any]:
    with db_session() as conn:
        call = conn.execute(
            "SELECT * FROM calls WHERE call_id = ?", (call_id,)
        ).fetchone()
        if not call:
            raise HTTPException(status_code=404, detail="Call not found")
        events = conn.execute(
            "SELECT * FROM events WHERE call_id = ? ORDER BY event_id ASC", (call_id,)
        ).fetchall()
        summary_row = conn.execute(
            "SELECT * FROM call_summaries WHERE call_id = ?", (call_id,)
        ).fetchone()
    return {
        "call": dict(call),
        "events": [
            {**dict(e), "payload": json.loads(e["payload_json"])} for e in events
        ],
        "summary": dict(summary_row) if summary_row else None,
    }


@router.get("/claims")
def list_claims(limit: int = Query(default=50, ge=1, le=200)) -> dict[str, Any]:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT cl.*, cu.full_name AS customer_name, cu.phone
            FROM claims cl
            JOIN customers cu ON cu.customer_id = cl.customer_id
            ORDER BY cl.created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    items = []
    for r in rows:
        d = dict(r)
        d["phone_masked"] = mask_phone(d.pop("phone", None))
        d["requires_human_approval"] = bool(d["requires_human_approval"])
        if d.get("damage_assessment_json"):
            d["damage_assessment"] = json.loads(d["damage_assessment_json"])
        items.append(d)
    return {"items": items, "count": len(items), "is_synthetic": True}


@router.get("/handoffs")
def list_handoffs(status: str | None = None) -> dict[str, Any]:
    with db_session() as conn:
        if status:
            rows = conn.execute(
                "SELECT * FROM handoffs WHERE status = ? ORDER BY created_at DESC",
                (status,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM handoffs ORDER BY created_at DESC"
            ).fetchall()

        items = []
        for r in rows:
            d = dict(r)
            d["suggested_next_steps"] = json.loads(
                d.pop("suggested_next_steps_json", "[]")
            )
            ev_rows = conn.execute(
                "SELECT event_type, payload_json, created_at FROM events WHERE call_id = ? ORDER BY event_id ASC",
                (d["call_id"],),
            ).fetchall()
            transcript = []
            sentiment_history = []
            for ev in ev_rows:
                p = json.loads(ev["payload_json"])
                if ev["event_type"] == "transcript":
                    transcript.append(p)
                elif ev["event_type"] == "turn_insight":
                    sentiment_history.append(
                        {"sentiment": p.get("sentiment", 0), "intent": p.get("intent"), "language": p.get("language")}
                    )
            d["transcript"] = transcript
            d["sentiment_history"] = sentiment_history
            items.append(d)
    return {"items": items, "count": len(items), "is_synthetic": True}


@router.post("/handoffs")
def create_manual_handoff(body: ManualHandoffRequest) -> dict[str, Any]:
    handoff_id = f"HND-{uuid.uuid4().hex[:8].upper()}"
    urg = body.urgency if body.urgency in {"low", "medium", "high", "critical"} else "high"
    summary = body.ai_summary or (
        f"Live Ops escalation for call {body.call_id} "
        f"(policy {mask_policy_number(body.policy_number)}): {body.reason}"
    )
    steps = [
        "Acknowledge caller emotion and confirm full context was transferred",
        f"Review escalation reason: {body.reason}",
        "Complete policy/claim follow-up within SLA",
    ]
    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO handoffs
            (handoff_id, call_id, customer_id, policy_number, reason, urgency, ai_summary, suggested_next_steps_json, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'queued')
            """,
            (
                handoff_id,
                body.call_id,
                body.customer_id,
                body.policy_number,
                body.reason,
                urg,
                summary,
                json.dumps(steps),
            ),
        )
    return {"ok": True, "handoff_id": handoff_id, "status": "queued", "urgency": urg}


@router.post("/handoffs/{handoff_id}/accept")
def accept_handoff(handoff_id: str, agent_name: str = "Supervisor-Anjali") -> dict[str, Any]:
    with db_session() as conn:
        res = conn.execute(
            "UPDATE handoffs SET status = 'accepted', assigned_agent = ? WHERE handoff_id = ?",
            (agent_name, handoff_id),
        )
        if res.rowcount == 0:
            raise HTTPException(status_code=404, detail="Handoff not found")
    return {"ok": True, "handoff_id": handoff_id, "status": "accepted", "assigned_agent": agent_name}


@router.post("/handoffs/{handoff_id}/resolve")
def resolve_handoff(handoff_id: str) -> dict[str, Any]:
    with db_session() as conn:
        res = conn.execute(
            "UPDATE handoffs SET status = 'resolved', resolved_at = datetime('now') WHERE handoff_id = ?",
            (handoff_id,),
        )
        if res.rowcount == 0:
            raise HTTPException(status_code=404, detail="Handoff not found")
    return {"ok": True, "handoff_id": handoff_id, "status": "resolved"}


@router.get("/sms")
def list_sms(limit: int = Query(default=30, ge=1, le=100)) -> dict[str, Any]:
    with db_session() as conn:
        rows = conn.execute(
            "SELECT * FROM sms_log ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
    return {"items": [dict(r) for r in rows], "count": len(rows), "is_mock": True}


@router.get("/emails")
def list_emails(limit: int = Query(default=30, ge=1, le=100)) -> dict[str, Any]:
    with db_session() as conn:
        rows = conn.execute(
            "SELECT * FROM email_log ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
    return {"items": [dict(r) for r in rows], "count": len(rows)}


@router.get("/audit")
def list_audit_log(
    action_type: str | None = None,
    status: str | None = None,
    limit: int = Query(default=100, ge=1, le=300),
) -> dict[str, Any]:
    sql = "SELECT * FROM audit_log WHERE 1=1"
    params: list[Any] = []
    if action_type:
        sql += " AND action_type = ?"
        params.append(action_type)
    if status:
        sql += " AND status = ?"
        params.append(status)
    sql += " ORDER BY audit_id DESC LIMIT ?"
    params.append(limit)
    with db_session() as conn:
        rows = conn.execute(sql, tuple(params)).fetchall()
    return {
        "items": [
            {**dict(r), "details_masked": json.loads(r["details_masked_json"])}
            for r in rows
        ],
        "count": len(rows),
    }


@router.get("/metrics")
def get_metrics() -> dict[str, Any]:
    settings = get_settings()
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM calls").fetchall()

    if not rows:
        return {
            "total_calls": 0,
            "containment_pct": 0.0,
            "fcr_pct": 0.0,
            "avg_wait_seconds": 0.0,
            "avg_handle_seconds": 0.0,
            "p50_latency_ms": 0.0,
            "p95_latency_ms": 0.0,
            "avg_cost_inr": 0.0,
            "language_distribution": [],
            "intent_distribution": [],
            "sentiment_trend": [],
            "pricing": {
                "human_agent_cost_per_call_inr": settings.human_agent_cost_per_call_inr,
                "usd_to_inr": settings.usd_to_inr,
                "price_live_text_input_per_1m": settings.price_live_text_input_per_1m,
                "price_live_audio_input_per_1m": settings.price_live_audio_input_per_1m,
                "price_live_text_output_per_1m": settings.price_live_text_output_per_1m,
                "price_live_audio_output_per_1m": settings.price_live_audio_output_per_1m,
            },
            "is_synthetic": True,
        }

    total = len(rows)
    contained_count = sum(1 for r in rows if r["contained"])
    fcr_count = sum(1 for r in rows if r["fcr"])
    avg_wait = round(sum(r["wait_seconds"] for r in rows) / total, 2)
    avg_handle = round(sum(r["duration_seconds"] for r in rows) / total, 1)

    p50_vals = sorted(r["p50_latency_ms"] for r in rows if r["p50_latency_ms"] is not None)
    p95_vals = sorted(r["p95_latency_ms"] for r in rows if r["p95_latency_ms"] is not None)
    p50 = round(statistics.median(p50_vals), 1) if p50_vals else 0.0
    p95 = round(p95_vals[int(0.95 * (len(p95_vals) - 1))], 1) if p95_vals else 0.0

    # Recompute cost from tokens using editable price settings so runtime edits take effect immediately
    resolved_costs = []
    for r in rows:
        if r["contained"]:
            usd = (
                (r["input_audio_tokens"] / 1_000_000) * settings.price_live_audio_input_per_1m
                + (r["input_text_tokens"] / 1_000_000) * settings.price_live_text_input_per_1m
                + (r["output_audio_tokens"] / 1_000_000) * settings.price_live_audio_output_per_1m
                + (r["output_text_tokens"] / 1_000_000) * settings.price_live_text_output_per_1m
            )
            inr = usd * settings.usd_to_inr
            resolved_costs.append(inr if inr > 0 else float(r["cost_inr"]))

    avg_cost_inr = round(
        sum(resolved_costs) / len(resolved_costs) if resolved_costs else 0.0, 2
    )

    lang_counts: dict[str, int] = {}
    intent_counts: dict[str, int] = {}
    daily_sentiments: dict[str, list[float]] = {}
    for r in rows:
        lang_counts[r["language"]] = lang_counts.get(r["language"], 0) + 1
        intent_counts[r["intent"]] = intent_counts.get(r["intent"], 0) + 1
        day = str(r["started_at"])[:10]
        daily_sentiments.setdefault(day, []).append(float(r["sentiment"]))

    sentiment_trend = [
        {"date": day, "avg_sentiment": round(sum(vals) / len(vals), 3), "calls": len(vals)}
        for day, vals in sorted(daily_sentiments.items())
    ]

    return {
        "total_calls": total,
        "containment_pct": round((contained_count / total) * 100, 1),
        "fcr_pct": round((fcr_count / total) * 100, 1),
        "avg_wait_seconds": avg_wait,
        "avg_handle_seconds": avg_handle,
        "p50_latency_ms": p50,
        "p95_latency_ms": p95,
        "avg_cost_inr": avg_cost_inr,
        "language_distribution": [
            {"language": k, "count": v} for k, v in sorted(lang_counts.items())
        ],
        "intent_distribution": [
            {"intent": k, "count": v} for k, v in sorted(intent_counts.items())
        ],
        "sentiment_trend": sentiment_trend,
        "pricing": {
            "human_agent_cost_per_call_inr": settings.human_agent_cost_per_call_inr,
            "usd_to_inr": settings.usd_to_inr,
            "price_live_text_input_per_1m": settings.price_live_text_input_per_1m,
            "price_live_audio_input_per_1m": settings.price_live_audio_input_per_1m,
            "price_live_text_output_per_1m": settings.price_live_text_output_per_1m,
            "price_live_audio_output_per_1m": settings.price_live_audio_output_per_1m,
        },
        "is_synthetic": True,
    }


@router.post("/settings/pricing")
def update_pricing(body: PricingUpdate) -> dict[str, Any]:
    s = get_settings()
    for field, val in body.model_dump(exclude_none=True).items():
        setattr(s, field, val)
    return {"ok": True, "pricing": get_metrics()["pricing"]}


@router.get("/insights")
def get_insights() -> dict[str, Any]:
    with db_session() as conn:
        calls = conn.execute("SELECT intent, sentiment, outcome FROM calls").fetchall()
        summaries = conn.execute(
            "SELECT * FROM call_summaries ORDER BY created_at DESC LIMIT 20"
        ).fetchall()

    # Cluster themes from seeded + live calls
    clusters = {
        "claim_delays": {
            "theme": "Claim & Surveyor Delays",
            "count": sum(1 for c in calls if c["intent"] == "claim_status"),
            "quotes": [
                "Mera health claim 7 din se pending dikha raha hai, hospital desk bol raha query hai.",
                "Surveyor kab tak aayega Ahmedabad workshop par?",
            ],
        },
        "premium_confusion": {
            "theme": "Lapsed Policy, Grace Period & NCB Confusion",
            "count": sum(1 for c in calls if c["intent"] == "renewal_quote"),
            "quotes": [
                "Policy sirf 15 din pehle expire hui, kya mera NCB bach jayega?",
                "Two-wheeler break-in inspection fee kyun lag rahi hai?",
            ],
        },
        "documents_confusion": {
            "theme": "Claim Documents & FIR Checklist",
            "count": sum(1 for c in calls if c["intent"] in {"claim_fnol", "policy_coverage"}),
            "quotes": [
                "Kya minor bumper scratch ke liye bhi police FIR chahiye?",
                "Paani bharne se engine lock ho gaya, RC ke saath kya submit karun?",
            ],
        },
        "cashless_hospital": {
            "theme": "Network Hospital Cashless Pre-Auth",
            "count": sum(1 for c in calls if c["intent"] == "cashless_hospital"),
            "quotes": [
                "Emergency admission hua hai, cashless approval kitni der mein milega?",
            ],
        },
    }

    live_summaries = [
        {
            **dict(s),
            "next_steps": json.loads(s["next_steps_json"]),
            "tags": json.loads(s["tags_json"]),
            "themes": json.loads(s["themes_json"]),
        }
        for s in summaries
    ]
    return {
        "clusters": list(clusters.values()),
        "recent_summaries": live_summaries,
        "qa_averages": {
            "empathy": round(sum(s["qa_empathy"] for s in summaries) / len(summaries), 2) if summaries else 4.7,
            "accuracy": round(sum(s["qa_accuracy"] for s in summaries) / len(summaries), 2) if summaries else 4.8,
            "compliance": round(sum(s["qa_compliance"] for s in summaries) / len(summaries), 2) if summaries else 4.9,
        },
    }


@router.get("/kb")
def list_kb_docs() -> dict[str, Any]:
    with db_session() as conn:
        rows = conn.execute(
            "SELECT doc_id, title, category, source_language, content, chunks_count, approved, is_synthetic, created_at FROM kb_docs ORDER BY doc_id"
        ).fetchall()
    return {"items": [dict(r) for r in rows], "count": len(rows)}


@router.get("/kb/search")
def search_kb(q: str = Query(..., min_length=2)) -> dict[str, Any]:
    store = get_vector_store()
    return {"query": q, "results": store.search(q, top_k=3)}


@router.post("/kb/docs")
def add_kb_doc(body: KbDocCreate) -> dict[str, Any]:
    doc_id = f"DOC-CUSTOM-{uuid.uuid4().hex[:6].upper()}"
    clause = body.clause or doc_id.replace("DOC-", "")
    lang = body.source_language if body.source_language in {"en", "hi", "gu"} else "en"
    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO kb_docs (doc_id, title, category, source_language, content, chunks_count, approved, is_synthetic)
            VALUES (?, ?, ?, ?, ?, 1, 1, 0)
            """,
            (doc_id, body.title, body.category, lang, body.text),
        )
    store = get_vector_store()
    total_chunks = store.add_document_live(
        doc_id=doc_id,
        clause=clause,
        title=body.title,
        category=body.category,
        source_language=lang,
        text=body.text,
    )
    return {"ok": True, "doc_id": doc_id, "clause": clause, "chunks_indexed": total_chunks}


@router.post("/kb/capture-voice")
async def capture_kb_by_voice(body: KbVoiceCaptureRequest) -> dict[str, Any]:
    """Structure a spoken frontline staff tip into a pending KB entry."""
    raw = body.transcript.strip()
    if not raw:
        raise HTTPException(status_code=400, detail="Transcript required")

    structured = {
        "title": raw[:60].strip().rstrip(".") + ("..." if len(raw) > 60 else ""),
        "body": raw,
        "category": "field_tip",
        "tags": ["frontline_tip", body.language],
        "source_language": "hi" if body.language == "hindi" else ("gu" if body.language == "gujarati" else "en"),
    }

    settings = get_settings()
    if settings.has_gemini_credentials:
        try:
            from google import genai
            from google.genai import types

            client = (
                genai.Client(
                    vertexai=True,
                    project=settings.google_cloud_project,
                    location=settings.google_cloud_location,
                )
                if settings.google_genai_use_vertexai
                else genai.Client(api_key=settings.gemini_api_key)
            )
            prompt = (
                "Convert this spoken insurance field tip into a structured KB article JSON with keys: "
                "title (concise string), body (clear SOP paragraph), category (motor_policy|health_policy|claim_sop|field_tip), "
                "tags (list of 2-4 lowercase tags), source_language (en|hi|gu).\n"
                f"Spoken tip: {raw!r}"
            )
            resp = await client.aio.models.generate_content(
                model=settings.gemini_text_model,
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            m = re.search(r"\{.*\}", resp.text or "", re.DOTALL)
            if m:
                parsed = json.loads(m.group(0))
                structured.update({k: v for k, v in parsed.items() if k in structured})
        except Exception:
            pass

    pending_id = f"KBP-{uuid.uuid4().hex[:6].upper()}"
    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO kb_pending (pending_id, title, category, source_language, body, tags_json, raw_transcript, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'pending')
            """,
            (
                pending_id,
                structured["title"],
                structured["category"],
                structured["source_language"],
                structured["body"],
                json.dumps(structured["tags"]),
                raw,
            ),
        )
    return {"ok": True, "pending_id": pending_id, **structured}


@router.get("/kb/pending")
def list_pending_kb() -> dict[str, Any]:
    with db_session() as conn:
        rows = conn.execute(
            "SELECT * FROM kb_pending WHERE status = 'pending' ORDER BY created_at DESC"
        ).fetchall()
    return {
        "items": [{**dict(r), "tags": json.loads(r["tags_json"])} for r in rows],
        "count": len(rows),
    }


@router.post("/kb/pending/{pending_id}/approve")
def approve_pending_kb(pending_id: str) -> dict[str, Any]:
    with db_session() as conn:
        row = conn.execute(
            "SELECT * FROM kb_pending WHERE pending_id = ?", (pending_id,)
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Pending KB entry not found")
        doc_id = f"DOC-TIP-{uuid.uuid4().hex[:6].upper()}"
        clause = f"TIP-{pending_id[-4:]}"
        conn.execute(
            """
            INSERT INTO kb_docs (doc_id, title, category, source_language, content, chunks_count, approved, is_synthetic)
            VALUES (?, ?, ?, ?, ?, 1, 1, 0)
            """,
            (doc_id, row["title"], row["category"], row["source_language"], row["body"]),
        )
        conn.execute(
            "UPDATE kb_pending SET status = 'approved' WHERE pending_id = ?", (pending_id,)
        )

    store = get_vector_store()
    store.add_document_live(
        doc_id=doc_id,
        clause=clause,
        title=row["title"],
        category=row["category"],
        source_language=row["source_language"],
        text=row["body"],
    )
    return {"ok": True, "pending_id": pending_id, "doc_id": doc_id, "clause": clause}


@router.get("/replay/latest")
def latest_replay() -> dict[str, Any]:
    return get_latest_replay()


@router.post("/demo/reset")
def reset_demo_data() -> dict[str, Any]:
    counts = seed_database(reset=True)
    kb_summary = ingest_knowledge_base(force_offline=not get_settings().has_gemini_credentials)
    get_vector_store.cache_clear()
    return {"ok": True, "seeded": counts, "kb": kb_summary}


@router.get("/evals/cases")
def get_eval_cases() -> dict[str, Any]:
    cases = load_golden_cases()
    return {"items": cases, "count": len(cases)}


@router.post("/evals/run")
async def trigger_evals(limit: int = Query(default=40, ge=1, le=40), offline: bool = False) -> dict[str, Any]:
    return await run_evals(limit=limit, force_offline=offline)
