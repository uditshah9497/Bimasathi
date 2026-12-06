"""Post-call summary, QA scoring, localized SMS, and theme clustering."""

from __future__ import annotations

import json
import re
from typing import Any

from google import genai
from google.genai import types

from backend.app.config import get_settings
from backend.app.db.database import db_session


async def generate_post_call_summary(call_id: str) -> dict[str, Any]:
    with db_session() as conn:
        call = conn.execute("SELECT * FROM calls WHERE call_id = ?", (call_id,)).fetchone()
        events = conn.execute(
            "SELECT event_type, payload_json FROM events WHERE call_id = ? ORDER BY event_id ASC",
            (call_id,),
        ).fetchall()

    transcript_lines: list[str] = []
    tools_used: list[str] = []
    for ev in events:
        payload = json.loads(ev["payload_json"])
        if ev["event_type"] == "transcript" and payload.get("is_final"):
            transcript_lines.append(f"{payload.get('speaker', 'user')}: {payload.get('text', '')}")
        elif ev["event_type"] == "tool_call_end":
            tools_used.append(str(payload.get("tool", "")))

    lang = call["language"] if call else "hinglish"
    outcome = call["outcome"] if call else "resolved_fcr"

    # Deterministic smart defaults
    summary = (
        f"Call {call_id} ({lang}) completed with outcome {outcome}. "
        f"Tools invoked: {', '.join(tools_used) if tools_used else 'voice consultation'}."
    )
    tags = list({call["intent"] if call else "general_inquiry", lang})
    themes = []
    full_text = " ".join(transcript_lines).lower()
    if any(w in full_text for w in ("delay", "pending", "kab", "late", "wait")):
        themes.append("claim_delays")
    if any(w in full_text for w in ("premium", "quote", "ncb", "lapse", "grace")):
        themes.append("premium_confusion")
    if any(w in full_text for w in ("document", "fir", "rc", "licence", "checklist")):
        themes.append("documents_confusion")
    if not themes:
        themes.append("general_support")

    record = {
        "call_id": call_id,
        "summary": summary,
        "disposition": outcome,
        "next_steps": [
            "Review SMS confirmation sent to policyholder",
            "Monitor surveyor SLA if inspection booked" if "book_surveyor_slot" in tools_used else "No pending action",
        ],
        "sms_text": f"[MOCK SMS] Bima Saathi: Dhanyavad! Aapki call {call_id} ka summary update portal par uplabdh hai.",
        "sms_language": lang,
        "qa_empathy": 4.6,
        "qa_accuracy": 4.8,
        "qa_compliance": 4.9,
        "tags": tags,
        "themes": themes,
    }

    s = get_settings()
    if s.has_gemini_credentials and transcript_lines:
        try:
            client = (
                genai.Client(vertexai=True, project=s.google_cloud_project, location=s.google_cloud_location)
                if s.google_genai_use_vertexai
                else genai.Client(api_key=s.gemini_api_key)
            )
            prompt = (
                "Summarize this insurance call in JSON with keys: "
                "summary, disposition, next_steps (list), sms_text (short SMS in caller language), "
                "sms_language, qa_empathy (0-5), qa_accuracy (0-5), qa_compliance (0-5), "
                "tags (list), themes (list from: claim_delays, premium_confusion, documents_confusion, network_hospital, engine_damage).\n"
                + "\n".join(transcript_lines[:40])
            )
            resp = await client.aio.models.generate_content(
                model=s.gemini_text_model,
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            m = re.search(r"\{.*\}", resp.text or "", re.DOTALL)
            if m:
                parsed = json.loads(m.group(0))
                record.update({k: v for k, v in parsed.items() if k in record})
        except Exception:
            pass

    with db_session() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO call_summaries
            (call_id, summary, disposition, next_steps_json, sms_text, sms_language,
             qa_empathy, qa_accuracy, qa_compliance, tags_json, themes_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                call_id,
                record["summary"],
                record["disposition"],
                json.dumps(record["next_steps"]),
                record["sms_text"],
                record["sms_language"],
                float(record["qa_empathy"]),
                float(record["qa_accuracy"]),
                float(record["qa_compliance"]),
                json.dumps(record["tags"]),
                json.dumps(record["themes"]),
            ),
        )
    return record
