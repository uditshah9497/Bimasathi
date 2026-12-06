"""Session replay recorder & loader for demo backup mode."""

from __future__ import annotations

import base64
import json
import time
from pathlib import Path
from typing import Any

from backend.app.config import get_settings


class SessionReplayRecorder:
    def __init__(self, call_id: str):
        self.call_id = call_id
        self.t0 = time.monotonic()
        self.frames: list[dict[str, Any]] = []

    def record_event(self, payload: dict[str, Any]) -> None:
        self.frames.append(
            {
                "kind": "json",
                "offset_ms": round((time.monotonic() - self.t0) * 1000, 1),
                "data": payload,
            }
        )

    def record_audio(self, pcm24k: bytes) -> None:
        if not pcm24k:
            return
        self.frames.append(
            {
                "kind": "audio_b64",
                "offset_ms": round((time.monotonic() - self.t0) * 1000, 1),
                "data": base64.b64encode(pcm24k).decode("ascii"),
            }
        )

    def save(self) -> Path | None:
        if len(self.frames) < 2:
            return None
        rdir = get_settings().replay_path
        rdir.mkdir(parents=True, exist_ok=True)
        bundle = {
            "call_id": self.call_id,
            "recorded_at_epoch": int(time.time()),
            "frames": self.frames[:1500],
        }
        last_file = rdir / "last_session.json"
        last_file.write_text(
            json.dumps(bundle, ensure_ascii=False), encoding="utf-8"
        )
        return last_file


def get_latest_replay() -> dict[str, Any]:
    rdir = get_settings().replay_path
    last_file = rdir / "last_session.json"
    if last_file.exists():
        return json.loads(last_file.read_text(encoding="utf-8"))
    return build_synthetic_demo_replay()


def build_synthetic_demo_replay() -> dict[str, Any]:
    """Fallback deterministic replay of the Ramesh Gujarati/Hinglish motor claim flow."""
    frames = [
        {"kind": "json", "offset_ms": 0, "data": {"type": "status", "state": "live", "detail": "Replay mode (offline backup)", "call_id": "REPLAY-RAMESH"}},
        {"kind": "json", "offset_ms": 350, "data": {"type": "transcript", "speaker": "agent", "text": "Namaste! Main Saathi hoon, Bima Saathi AI assistant. Aaj main aapki kaise madad kar sakti hoon?", "is_final": True}},
        {"kind": "json", "offset_ms": 1400, "data": {"type": "transcript", "speaker": "user", "text": "Kem cho, mari gaadi no accident thayo chhe Ahmedabad ma. Policy BS-MOT-2025-1001, DOB 1982.", "is_final": True}},
        {"kind": "json", "offset_ms": 1700, "data": {"type": "turn_insight", "speaker": "user", "language": "gujarati", "intent": "claim_fnol", "sentiment": -0.35, "confidence": 0.91, "suggested_reply": "Verify policy BS-MOT-2025-1001 and check Engine Protect clause.", "next_best_action": "verify_customer"}},
        {"kind": "json", "offset_ms": 1820, "data": {"type": "latency_sample", "latency_ms": 680}},
        {"kind": "json", "offset_ms": 1950, "data": {"type": "tool_call_start", "tool": "verify_customer", "args": {"policy_number": "BS-MOT****01", "dob_year": "***"}, "call_item_id": "r1"}},
        {"kind": "json", "offset_ms": 2020, "data": {"type": "tool_call_end", "tool": "verify_customer", "duration_ms": 6.4, "ok": True, "call_item_id": "r1", "result": {"ok": True, "verified": True, "customer_name": "Rameshbhai Patel"}}},
        {"kind": "json", "offset_ms": 2150, "data": {"type": "tool_call_start", "tool": "search_knowledge", "args": {"query": "motor accident water engine protect"}, "call_item_id": "r2"}},
        {"kind": "json", "offset_ms": 2230, "data": {"type": "tool_call_end", "tool": "search_knowledge", "duration_ms": 9.1, "ok": True, "call_item_id": "r2", "result": {"ok": True}}},
        {"kind": "json", "offset_ms": 2250, "data": {"type": "retrieval", "query": "motor accident water engine protect", "chunks": [{"doc_id": "DOC-MOT-ADD-02", "clause": "MOT-ADD-02", "title": "Engine Protection & Hydrostatic Lock Add-on", "text": "Engine Protection add-on covers consequential damage to internal engine parts caused by water ingression...", "score": 0.89, "source_language": "en"}]}},
        {"kind": "json", "offset_ms": 2650, "data": {"type": "transcript", "speaker": "agent", "text": "Rameshbhai, mane dukh chhe ke accident thayo. Tamari policy active chhe ane Engine Protection clause MOT-ADD-02 mujab water damage cover chhe. Hu claim register karu?", "is_final": False}},
        {"kind": "json", "offset_ms": 3400, "data": {"type": "interrupted", "interruption_count": 1}},
        {"kind": "json", "offset_ms": 3600, "data": {"type": "transcript", "speaker": "user", "text": "Haan, pan estimate 35,000 nathi, 42,000 chhe. Kal 2026-11-30 ni incident chhe. Register karo.", "is_final": True}},
        {"kind": "json", "offset_ms": 3950, "data": {"type": "latency_sample", "latency_ms": 740}},
        {"kind": "json", "offset_ms": 4050, "data": {"type": "tool_call_start", "tool": "propose_action", "args": {"action_type": "create_claim", "params": {"policy_number": "BS-MOT****01", "city": "Ahmedabad", "estimated_amount_inr": 42000}}, "call_item_id": "r3"}},
        {"kind": "json", "offset_ms": 4120, "data": {"type": "tool_call_end", "tool": "propose_action", "duration_ms": 4.2, "ok": True, "call_item_id": "r3", "result": {"ok": True, "token": "ACT-REPLAY01"}}},
        {"kind": "json", "offset_ms": 4140, "data": {"type": "confirmation_request", "token": "ACT-REPLAY01", "action_type": "create_claim", "summary": "Register motor claim on BS-MOT-2025-1001 for 2026-11-30 in Ahmedabad (estimated INR 42,000)."}},
        {"kind": "json", "offset_ms": 4500, "data": {"type": "transcript", "speaker": "agent", "text": "Hu confirm karu chhu: Policy BS-MOT-2025-1001 par 42,000 rupiya nu claim register karvanu chhe. Shu hu aa confirm karu?", "is_final": True}},
        {"kind": "json", "offset_ms": 5400, "data": {"type": "transcript", "speaker": "user", "text": "Haan ji, confirm karo.", "is_final": True}},
        {"kind": "json", "offset_ms": 5700, "data": {"type": "latency_sample", "latency_ms": 620}},
        {"kind": "json", "offset_ms": 5800, "data": {"type": "tool_call_start", "tool": "confirm_action", "args": {"token": "ACT-REPLAY01"}, "call_item_id": "r4"}},
        {"kind": "json", "offset_ms": 5860, "data": {"type": "tool_call_end", "tool": "confirm_action", "duration_ms": 8.8, "ok": True, "call_item_id": "r4", "result": {"ok": True, "claim_id": "CLM-RPLY001", "status": "registered", "sms_sent_mock": True}}},
        {"kind": "json", "offset_ms": 6100, "data": {"type": "transcript", "speaker": "agent", "text": "Tamaro claim CLM-RPLY001 register thai gayo chhe ane SMS mokli didho chhe.", "is_final": True}},
        {"kind": "json", "offset_ms": 6500, "data": {"type": "status", "state": "ended", "detail": "Replay finished"}},
    ]
    return {"call_id": "REPLAY-RAMESH", "recorded_at_epoch": int(time.time()), "frames": frames}
