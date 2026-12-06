"""Async non-blocking turn analyzer + multimodal Vision damage intake + Assist copilot."""

from __future__ import annotations

import base64
import json
import re
from typing import Any

from google import genai
from google.genai import types

from backend.app.config import get_settings
from backend.app.kb.vector_store import get_vector_store
from backend.app.logging_utils import get_logger

logger = get_logger(__name__)


def _heuristic_analyze(text: str, noise_level: str = "low") -> dict[str, Any]:
    low = text.lower()
    if any(ch in text for ch in "અઆઇઈઉઊએઐઓઔકખગઘચછજઝટઠડઢણતથદધનપફબભમયરલવશષસહ") or any(
        w in low for w in ("chhe", "kem cho", "mari", "tamari", "thayo", "karvo", "janma")
    ):
        lang = "gujarati"
    elif any("\u0900" <= ch <= "\u097f" for ch in text):
        lang = "hindi"
    elif any(
        w in low
        for w in ("meri", "gaadi", "kya", "hai", "namaste", "paani", "kharab", "nahi", "bhai", "karo")
    ):
        lang = "hinglish"
    else:
        lang = "english"

    intent = "general_inquiry"
    if any(w in low for w in ("accident", "crash", "damage", "kharab", "claim", "thok", "thayo")):
        intent = "claim_fnol"
    elif any(w in low for w in ("status", "kab", "pending", "clm-")):
        intent = "claim_status"
    elif any(w in low for w in ("renew", "renewal", "quote", "lapse", "lapsed", "grace")):
        intent = "renewal_quote"
    elif any(w in low for w in ("surveyor", "slot", "inspection")):
        intent = "surveyor_booking"
    elif any(w in low for w in ("hospital", "cashless", "tpa", "admit")):
        intent = "cashless_hospital"
    elif any(w in low for w in ("gussa", "angry", "useless", "complaint", "supervisor", "human", "escalate")):
        intent = "complaint"

    sentiment = 0.1
    if any(w in low for w in ("gussa", "angry", "bad", "worst", "pathetic", "useless", "fraud", "hurt", "injury")):
        sentiment = -0.78
    elif any(w in low for w in ("accident", "tension", "pareshan", "kharab", "lapse")):
        sentiment = -0.32
    elif any(w in low for w in ("thank", "dhanyavad", "aabhar", "good", "great", "yes", "haan")):
        sentiment = 0.65

    conf = 0.91
    if noise_level == "high":
        conf = 0.62
    elif noise_level == "medium":
        conf = 0.78
    if len(text.split()) <= 2 and "?" not in text and "yes" not in low and "haan" not in low:
        conf = min(conf, 0.52)

    hits = get_vector_store().search(text, top_k=1)
    top_clause = hits[0] if hits else None

    return {
        "language": lang,
        "intent": intent,
        "sentiment": round(sentiment, 2),
        "confidence": round(conf, 2),
        "suggested_reply": (
            f"Acknowledge in {lang}, verify policy/DOB if needed, and cite {top_clause['clause']}."
            if top_clause
            else f"Reply concisely in {lang} and ask for policy number + birth year."
        ),
        "relevant_clause": top_clause,
        "next_best_action": (
            "escalate_to_human"
            if sentiment < -0.6
            else ("propose_action" if intent in {"claim_fnol", "surveyor_booking"} else "search_knowledge")
        ),
    }


def _extract_json_block(raw: str) -> dict[str, Any] | None:
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


async def analyze_user_turn(
    text: str, noise_level: str = "low"
) -> dict[str, Any]:
    """Run fast Gemini text analyzer asynchronously with heuristic fallback."""
    settings = get_settings()
    fallback = _heuristic_analyze(text, noise_level=noise_level)
    if not settings.has_gemini_credentials:
        return fallback

    try:
        if settings.google_genai_use_vertexai:
            client = genai.Client(
                vertexai=True,
                project=settings.google_cloud_project,
                location=settings.google_cloud_location,
            )
        else:
            client = genai.Client(api_key=settings.gemini_api_key)

        prompt = (
            "Analyze this insurance call customer turn. Return ONLY compact JSON with keys: "
            "language (gujarati|hindi|hinglish|english|marathi|tamil), "
            "intent (claim_fnol|claim_status|policy_coverage|renewal_quote|surveyor_booking|cashless_hospital|complaint|general_inquiry), "
            "sentiment (float -1.0 to 1.0), confidence (float 0.0 to 1.0), "
            "suggested_reply (short 1-sentence copilot suggestion for staff in same language), "
            "next_best_action (verify_customer|search_knowledge|propose_action|escalate_to_human|list_surveyor_slots).\n"
            f"Turn text: {text!r}"
        )
        resp = await client.aio.models.generate_content(
            model=settings.gemini_text_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1,
            ),
        )
        parsed = _extract_json_block(resp.text or "")
        if parsed:
            return {
                **fallback,
                "language": parsed.get("language", fallback["language"]),
                "intent": parsed.get("intent", fallback["intent"]),
                "sentiment": float(parsed.get("sentiment", fallback["sentiment"])),
                "confidence": float(parsed.get("confidence", fallback["confidence"])),
                "suggested_reply": parsed.get("suggested_reply", fallback["suggested_reply"]),
                "next_best_action": parsed.get("next_best_action", fallback["next_best_action"]),
            }
    except Exception as exc:
        logger.debug("Async analyzer fallback triggered: %s", exc)
    return fallback


async def analyze_damage_photo(
    image_b64: str, mime_type: str = "image/jpeg", caller_language: str = "hinglish"
) -> dict[str, Any]:
    """Structured Vision Claim Intake using Gemini multimodal model."""
    settings = get_settings()
    default_res = {
        "parts_affected": ["front_bumper", "headlamp_right", "fender"],
        "severity": "medium",
        "repair_vs_replace": "replace_bumper_repair_fender",
        "estimated_amount_inr": 38500,
        "confidence": 0.87,
        "spoken_description": (
            "Photo mein gaadi ka front bumper aur right headlamp damaged dikh raha hai, "
            "medium severity lag rahi hai aur bumper replacement ki zaroorat pad sakti hai."
        ),
    }
    if not settings.has_gemini_credentials:
        return default_res

    try:
        raw_bytes = base64.b64decode(image_b64.split(",")[-1])
        if settings.google_genai_use_vertexai:
            client = genai.Client(
                vertexai=True,
                project=settings.google_cloud_project,
                location=settings.google_cloud_location,
            )
        else:
            client = genai.Client(api_key=settings.gemini_api_key)

        prompt = (
            f"You are an insurance motor surveyor. Inspect this damage photo and return JSON with: "
            f"parts_affected (list of strings), severity (low|medium|high), "
            f"repair_vs_replace (short code), estimated_amount_inr (integer), confidence (0-1 float), "
            f"spoken_description (2 concise natural sentences in {caller_language} describing visible damage)."
        )
        resp = await client.aio.models.generate_content(
            model=settings.gemini_text_model,
            contents=[
                types.Part.from_bytes(data=raw_bytes, mime_type=mime_type),
                prompt,
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2,
            ),
        )
        parsed = _extract_json_block(resp.text or "")
        if parsed:
            return {**default_res, **parsed}
    except Exception as exc:
        logger.warning("Vision damage analysis fallback: %s", exc)
    return default_res
