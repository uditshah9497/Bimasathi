"""Gemini Live API bidirectional audio/tool/vision/analyzer session bridge."""

from __future__ import annotations

import asyncio
import json
import statistics
import time
from typing import Any

from fastapi import WebSocket, WebSocketDisconnect
from google import genai
from google.genai import types

from backend.app.config import ROOT_DIR, get_settings
from backend.app.db.database import db_session
from backend.app.live.analyzer import analyze_damage_photo, analyze_user_turn
from backend.app.live.event_bus import CallEventBus
from backend.app.live.post_call import generate_post_call_summary
from backend.app.live.replay import SessionReplayRecorder
from backend.app.logging_utils import get_logger, mask_dict
from backend.app.tools.guardrails import CallSessionState
from backend.app.tools.registry import TOOL_DECLARATIONS, execute_tool_call
from backend.app.tools.write_tools import escalate_to_human

logger = get_logger(__name__)

SYSTEM_PROMPT_PATH = ROOT_DIR / "backend" / "prompts" / "system_prompt.md"


def load_system_prompt(mode: str = "customer", scenario: str = "inbound") -> str:
    base = SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")
    if mode == "assist":
        base += (
            "\n\nCURRENT SESSION MODE: **FRONTLINE STAFF / FIELD SURVEYOR ASSIST MODE**. "
            "Provide concise, clause-backed guidance, suggested replies, and next-best-action "
            "recommendations directly to the staff member."
        )
    if scenario == "outbound_renewal":
        base += (
            "\n\nOUTBOUND PROACTIVE RENEWAL CALL: You are initiating a polite proactive renewal "
            "reminder call to Sunita Sharma (policy BS-MOT-2025-4004, renewing in 7 days). "
            "Speak first: 'Namaste, I am Saathi from Bima Saathi. Your motor policy renews in 7 days—would you like a quick renewal quote?'"
        )
    return base


def build_genai_client() -> genai.Client:
    settings = get_settings()
    http_opts = {"api_version": settings.gemini_live_api_version}
    if settings.google_genai_use_vertexai:
        return genai.Client(
            vertexai=True,
            project=settings.google_cloud_project,
            location=settings.google_cloud_location,
            http_options=http_opts,
        )
    return genai.Client(api_key=settings.gemini_api_key, http_options=http_opts)


def build_live_config(
    mode: str = "customer",
    scenario: str = "inbound",
    resumption_handle: str | None = None,
) -> types.LiveConnectConfig:
    settings = get_settings()
    kwargs: dict[str, Any] = {
        "response_modalities": [types.Modality.AUDIO],
        "speech_config": types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(
                    voice_name=settings.gemini_live_voice
                )
            )
        ),
        "system_instruction": load_system_prompt(mode=mode, scenario=scenario),
        "tools": [types.Tool(function_declarations=TOOL_DECLARATIONS)],
        "input_audio_transcription": types.AudioTranscriptionConfig(),
        "output_audio_transcription": types.AudioTranscriptionConfig(),
        "realtime_input_config": types.RealtimeInputConfig(
            automatic_activity_detection=types.AutomaticActivityDetection(
                disabled=False,
                start_of_speech_sensitivity=types.StartSensitivity.START_SENSITIVITY_HIGH,
                end_of_speech_sensitivity=types.EndSensitivity.END_SENSITIVITY_LOW,
                prefix_padding_ms=settings.live_prefix_padding_ms,
                silence_duration_ms=settings.live_silence_duration_ms,
            )
        ),
        "session_resumption": types.SessionResumptionConfig(handle=resumption_handle),
        "context_window_compression": types.ContextWindowCompressionConfig(
            sliding_window=types.SlidingWindow()
        ),
    }
    if settings.enable_affective_dialog:
        kwargs["enable_affective_dialog"] = True
    if settings.enable_proactive_audio:
        kwargs["proactivity"] = types.ProactivityConfig(proactive_audio=True)

    return types.LiveConnectConfig(**kwargs)


class LiveCallBridge:
    """Manages one call across browser WebSocket <-> Gemini Live session(s)."""

    def __init__(
        self,
        call_id: str,
        websocket: WebSocket,
        mode: str = "customer",
        scenario: str = "inbound",
    ):
        self.call_id = call_id
        self.websocket = websocket
        self.mode = mode if mode in {"customer", "assist"} else "customer"
        self.scenario = scenario
        self.settings = get_settings()
        self.recorder = SessionReplayRecorder(call_id)
        self.bus = CallEventBus(call_id, websocket, recorder=self.recorder)
        self.session_state = CallSessionState(call_id=call_id)
        self.stop_event = asyncio.Event()
        self.resumption_handle: str | None = None
        self.active_live_session: Any = None
        self.live_ready = asyncio.Event()

        # Analyzer & conversation state
        self.user_turn_buffer: list[str] = []
        self.noise_level: str = "low"
        self.detected_language: str = "hinglish"
        self.detected_intent: str = "general_inquiry"
        self.sentiment_samples: list[float] = []
        self.side_tasks: set[asyncio.Task[Any]] = set()

        # Turn / latency / cost tracking
        self.turn_first_audio_sent = False
        self.last_user_speech_end_ms: int | None = None
        self.latency_samples_ms: list[float] = []
        self.interruption_count = 0
        self.started_at_monotonic = time.monotonic()

        self.usage_totals = {
            "input_audio_tokens": 0,
            "input_text_tokens": 0,
            "output_audio_tokens": 0,
            "output_text_tokens": 0,
            "total_tokens": 0,
            "cost_usd": 0.0,
            "cost_inr": 0.0,
        }

    def _spawn_side_task(self, coro: Any) -> None:
        task = asyncio.create_task(coro)
        self.side_tasks.add(task)
        task.add_done_callback(self.side_tasks.discard)

    async def _analyze_and_emit(self, text: str) -> None:
        clean = text.strip()
        if not clean:
            return
        insight = await analyze_user_turn(clean, noise_level=self.noise_level)
        self.detected_language = insight.get("language", self.detected_language)
        self.detected_intent = insight.get("intent", self.detected_intent)
        self.sentiment_samples.append(float(insight.get("sentiment", 0.0)))

        await self.bus.emit(
            "turn_insight",
            {"speaker": "user", "text": clean, **insight},
        )
        conf = float(insight.get("confidence", 1.0))
        if conf < 0.55:
            clar = self.session_state.record_clarification_failure(clean)
            await self.bus.emit("clarification_suggestion", clar)
            if clar.get("should_escalate"):
                handoff = escalate_to_human(
                    self.session_state,
                    reason="Max 3 failed speech clarifications under high noise",
                    urgency="high",
                )
                await self.bus.emit("handoff", handoff)

    async def _handle_damage_image(
        self, image_b64: str, mime_type: str = "image/jpeg"
    ) -> None:
        assessment = await analyze_damage_photo(
            image_b64, mime_type=mime_type, caller_language=self.detected_language
        )
        self.session_state.latest_damage_assessment = assessment
        await self.bus.emit("damage_assessment", assessment)
        if self.active_live_session is not None:
            desc = assessment.get("spoken_description", "")
            await self.active_live_session.send_realtime_input(
                text=(
                    f"[System Vision Intake Result: Visible damage assessment attached to claim draft: "
                    f"parts={assessment.get('parts_affected')}, severity={assessment.get('severity')}, "
                    f"hint={assessment.get('repair_vs_replace')}, estimate_inr={assessment.get('estimated_amount_inr')}. "
                    f"Briefly tell the caller in {self.detected_language}: {desc}]"
                )
            )

    def _create_call_row(self) -> None:
        with db_session() as conn:
            conn.execute(
                """
                INSERT INTO calls (call_id, mode, language, intent, outcome, is_synthetic)
                VALUES (?, ?, 'hinglish', 'general_inquiry', 'in_progress', 0)
                """,
                (self.call_id, self.mode),
            )

    def _finalize_call_row(self) -> None:
        duration = round(time.monotonic() - self.started_at_monotonic, 1)
        p50 = (
            round(statistics.median(self.latency_samples_ms), 1)
            if self.latency_samples_ms
            else None
        )
        sorted_lat = sorted(self.latency_samples_ms)
        p95 = (
            round(sorted_lat[int(0.95 * (len(sorted_lat) - 1))], 1)
            if sorted_lat
            else None
        )
        avg_sent = (
            round(sum(self.sentiment_samples) / len(self.sentiment_samples), 2)
            if self.sentiment_samples
            else 0.0
        )
        outcome = "escalated_human" if self.session_state.escalated else "resolved_fcr"
        contained = 0 if self.session_state.escalated else 1
        verified_pol = next(iter(self.session_state.verified_policy_numbers), None)

        with db_session() as conn:
            conn.execute(
                """
                UPDATE calls
                SET customer_id = ?, policy_number = ?, language = ?, intent = ?, sentiment = ?,
                    outcome = ?, contained = ?, fcr = ?,
                    duration_seconds = ?, p50_latency_ms = ?, p95_latency_ms = ?,
                    input_audio_tokens = ?, input_text_tokens = ?,
                    output_audio_tokens = ?, output_text_tokens = ?,
                    cost_usd = ?, cost_inr = ?, interruption_count = ?,
                    noise_level = ?, ended_at = datetime('now')
                WHERE call_id = ?
                """,
                (
                    self.session_state.verified_customer_id,
                    verified_pol,
                    self.detected_language,
                    self.detected_intent,
                    avg_sent,
                    outcome,
                    contained,
                    contained,
                    duration,
                    p50,
                    p95,
                    self.usage_totals["input_audio_tokens"],
                    self.usage_totals["input_text_tokens"],
                    self.usage_totals["output_audio_tokens"],
                    self.usage_totals["output_text_tokens"],
                    self.usage_totals["cost_usd"],
                    self.usage_totals["cost_inr"],
                    self.interruption_count,
                    self.noise_level,
                    self.call_id,
                ),
            )
        self.recorder.save()

    def _accumulate_usage(self, usage: types.UsageMetadata) -> dict[str, Any]:
        in_audio = 0
        in_text = 0
        out_audio = 0
        out_text = 0

        for item in usage.prompt_tokens_details or []:
            mod = str(item.modality or "").upper()
            cnt = int(item.token_count or 0)
            if "AUDIO" in mod:
                in_audio += cnt
            else:
                in_text += cnt

        for item in usage.response_tokens_details or []:
            mod = str(item.modality or "").upper()
            cnt = int(item.token_count or 0)
            if "AUDIO" in mod:
                out_audio += cnt
            else:
                out_text += cnt

        if in_audio == 0 and in_text == 0 and usage.prompt_token_count:
            in_text = int(usage.prompt_token_count)
        if out_audio == 0 and out_text == 0 and usage.response_token_count:
            out_audio = int(usage.response_token_count)

        self.usage_totals["input_audio_tokens"] += in_audio
        self.usage_totals["input_text_tokens"] += in_text
        self.usage_totals["output_audio_tokens"] += out_audio
        self.usage_totals["output_text_tokens"] += out_text
        self.usage_totals["total_tokens"] += int(usage.total_token_count or 0)

        cost_usd = (
            (self.usage_totals["input_audio_tokens"] / 1_000_000)
            * self.settings.price_live_audio_input_per_1m
            + (self.usage_totals["input_text_tokens"] / 1_000_000)
            * self.settings.price_live_text_input_per_1m
            + (self.usage_totals["output_audio_tokens"] / 1_000_000)
            * self.settings.price_live_audio_output_per_1m
            + (self.usage_totals["output_text_tokens"] / 1_000_000)
            * self.settings.price_live_text_output_per_1m
        )
        self.usage_totals["cost_usd"] = round(cost_usd, 6)
        self.usage_totals["cost_inr"] = round(cost_usd * self.settings.usd_to_inr, 3)
        return dict(self.usage_totals)

    async def _handle_tool_calls(
        self, live_session: Any, tool_call: types.LiveServerToolCall
    ) -> None:
        responses: list[types.FunctionResponse] = []
        for fc in tool_call.function_calls or []:
            name = fc.name or ""
            args = dict(fc.args or {})
            await self.bus.emit(
                "tool_call_start",
                {"tool": name, "args": mask_dict(args), "call_item_id": fc.id},
            )
            result, duration_ms = await asyncio.to_thread(
                execute_tool_call, self.session_state, name, args
            )
            await self.bus.emit(
                "tool_call_end",
                {
                    "tool": name,
                    "call_item_id": fc.id,
                    "duration_ms": duration_ms,
                    "ok": bool(result.get("ok")),
                    "result": result,
                },
            )
            if name == "verify_customer" and result.get("verified"):
                await self.bus.emit(
                    "caller_memory_updated",
                    {
                        "customer_id": result.get("customer_id"),
                        "customer_name": result.get("customer_name"),
                        "policy_number": result.get("policy_number"),
                        "dob_year": result.get("dob_year_remembered"),
                        "email_masked": result.get("email_masked"),
                    },
                )
            elif name == "search_knowledge" and result.get("ok"):
                await self.bus.emit(
                    "retrieval",
                    {"query": args.get("query", ""), "chunks": result.get("chunks", [])},
                )
            elif name == "propose_action" and result.get("ok"):
                await self.bus.emit("confirmation_request", result)
            elif name == "confirm_action" and result.get("ok"):
                await self.bus.emit("confirmation_cleared", {"result": result})
                await self.bus.emit("action_executed", {"undo_available": True, **result})
                if result.get("email_id"):
                    await self.bus.emit("email_sent", result)
                if result.get("requires_human_approval"):
                    await self.bus.emit("handoff", result)
            elif name == "undo_last_action" and result.get("ok"):
                await self.bus.emit("undo_completed", result)
            elif name == "escalate_to_human" and result.get("ok"):
                await self.bus.emit("handoff", result)

            responses.append(
                types.FunctionResponse(
                    id=fc.id,
                    name=name,
                    response={"result": result},
                )
            )

        if responses:
            await live_session.send_tool_response(function_responses=responses)

    async def _gemini_receive_loop(self, live_session: Any) -> str:
        async for message in live_session.receive():
            if self.stop_event.is_set():
                return "stopped"

            if message.session_resumption_update:
                upd = message.session_resumption_update
                if upd.resumable and upd.new_handle:
                    self.resumption_handle = upd.new_handle

            if message.go_away:
                await self.bus.emit(
                    "status",
                    {
                        "state": "reconnecting",
                        "detail": "Gemini Live session rotating; resuming seamlessly...",
                    },
                )
                return "go_away"

            if message.tool_call:
                await self._handle_tool_calls(live_session, message.tool_call)

            if message.usage_metadata:
                totals = self._accumulate_usage(message.usage_metadata)
                await self.bus.emit("usage_update", totals, persist=False)

            sc = message.server_content
            if not sc:
                continue

            if sc.interrupted:
                self.interruption_count += 1
                self.turn_first_audio_sent = False
                await self.bus.emit("flush_audio", {"reason": "barge_in"}, persist=False)
                await self.bus.emit(
                    "interrupted",
                    {"interruption_count": self.interruption_count},
                )
                continue

            if sc.input_transcription and sc.input_transcription.text:
                chunk_text = sc.input_transcription.text
                finished = bool(getattr(sc.input_transcription, "finished", False))
                self.user_turn_buffer.append(chunk_text)
                await self.bus.emit(
                    "transcript",
                    {
                        "speaker": "user",
                        "text": chunk_text,
                        "is_final": finished,
                    },
                )
                if finished:
                    full_turn = " ".join(self.user_turn_buffer).strip()
                    self.user_turn_buffer.clear()
                    self._spawn_side_task(self._analyze_and_emit(full_turn))

            if sc.output_transcription and sc.output_transcription.text:
                await self.bus.emit(
                    "transcript",
                    {
                        "speaker": "agent",
                        "text": sc.output_transcription.text,
                        "is_final": bool(getattr(sc.output_transcription, "finished", False)),
                    },
                )

            if sc.model_turn and sc.model_turn.parts:
                for part in sc.model_turn.parts:
                    if part.inline_data and part.inline_data.data:
                        if not self.turn_first_audio_sent:
                            self.turn_first_audio_sent = True
                            now_ms = int(time.time() * 1000)
                            payload: dict[str, Any] = {"agent_first_audio_ms": now_ms}
                            if self.last_user_speech_end_ms:
                                lat_ms = max(0.0, float(now_ms - self.last_user_speech_end_ms))
                                self.latency_samples_ms.append(lat_ms)
                                payload["latency_ms"] = round(lat_ms, 1)
                                payload["user_speech_end_ms"] = self.last_user_speech_end_ms
                                self.last_user_speech_end_ms = None
                            await self.bus.emit("agent_first_audio", payload)
                        self.recorder.record_audio(part.inline_data.data)
                        try:
                            await self.websocket.send_bytes(part.inline_data.data)
                        except Exception:
                            self.stop_event.set()
                            return "stopped"

            if sc.turn_complete:
                if self.user_turn_buffer:
                    full_turn = " ".join(self.user_turn_buffer).strip()
                    self.user_turn_buffer.clear()
                    self._spawn_side_task(self._analyze_and_emit(full_turn))
                self.turn_first_audio_sent = False
                await self.bus.emit("turn_complete", {})

        return "closed"

    async def _browser_receive_loop(self) -> None:
        pcm_frames_rx = 0
        silent_keepalive = bytes(640)  # 20ms of 16kHz PCM16 silence
        try:
            while not self.stop_event.is_set():
                try:
                    msg = await asyncio.wait_for(self.websocket.receive(), timeout=6.0)
                except asyncio.TimeoutError:
                    # Keep Gemini Live connection alive while caller pauses or uses text debug
                    if self.active_live_session is not None:
                        try:
                            await self.active_live_session.send_realtime_input(
                                audio=types.Blob(
                                    data=silent_keepalive, mime_type="audio/pcm;rate=16000"
                                )
                            )
                        except Exception:
                            pass
                    continue

                if msg["type"] == "websocket.disconnect":
                    self.stop_event.set()
                    break

                if msg.get("bytes") is not None:
                    pcm = msg["bytes"]
                    if pcm:
                        pcm_frames_rx += 1
                        if pcm_frames_rx == 1:
                            logger.info(
                                "Call %s receiving browser mic audio (%d bytes/chunk)",
                                self.call_id,
                                len(pcm),
                            )
                        if self.active_live_session is not None:
                            try:
                                await self.active_live_session.send_realtime_input(
                                    audio=types.Blob(data=pcm, mime_type="audio/pcm;rate=16000")
                                )
                            except Exception:
                                # Transient error during Gemini session rotation/reconnect; do not kill call
                                pass
                elif msg.get("text") is not None:
                    try:
                        data = json.loads(msg["text"])
                    except json.JSONDecodeError:
                        continue
                    msg_type = data.get("type")
                    if msg_type == "end_call":
                        self.stop_event.set()
                        break
                    elif msg_type == "noise_update":
                        vol = int(data.get("volume", 0))
                        self.noise_level = (
                            "high" if vol >= 50 else ("medium" if vol > 15 else "low")
                        )
                    elif msg_type == "user_speech_end":
                        self.last_user_speech_end_ms = int(
                            data.get("ts_ms") or time.time() * 1000
                        )
                        await self.bus.emit(
                            "latency_marker",
                            {"marker": "user_speech_end", "ts_ms": self.last_user_speech_end_ms},
                            persist=False,
                        )
                    elif msg_type == "latency_sample":
                        lat = float(data.get("latency_ms", 0))
                        if lat > 0:
                            self.latency_samples_ms.append(lat)
                            await self.bus.emit("latency_sample", {"latency_ms": round(lat, 1)})
                    elif msg_type == "text_input":
                        text = str(data.get("text", "")).strip()
                        if text:
                            self.last_user_speech_end_ms = int(time.time() * 1000)
                            await self.bus.emit(
                                "transcript",
                                {"speaker": "user", "text": text, "is_final": True, "source": "typed_debug"},
                            )
                            self._spawn_side_task(self._analyze_and_emit(text))
                            await self.live_ready.wait()
                            if self.active_live_session is not None:
                                try:
                                    await self.active_live_session.send_realtime_input(text=text)
                                except Exception as exc:
                                    logger.warning("text_input send error: %s", exc)
                    elif msg_type == "image_input":
                        img_b64 = str(data.get("data", ""))
                        mime = str(data.get("mime_type", "image/jpeg"))
                        if img_b64:
                            self._spawn_side_task(self._handle_damage_image(img_b64, mime))
                    elif msg_type == "undo_last":
                        res, dur = await asyncio.to_thread(
                            execute_tool_call, self.session_state, "undo_last_action", {}
                        )
                        await self.bus.emit(
                            "tool_call_end",
                            {
                                "tool": "undo_last_action",
                                "duration_ms": dur,
                                "ok": bool(res.get("ok")),
                                "result": res,
                            },
                        )
                        if res.get("ok"):
                            await self.bus.emit("undo_completed", res)
                            if self.active_live_session is not None:
                                try:
                                    await self.active_live_session.send_realtime_input(
                                        text=f"[System: Caller clicked Undo. Reverted {res.get('undone_action')}. Briefly confirm this to the caller.]"
                                    )
                                except Exception:
                                    pass
                    elif msg_type == "transfer_to_human":
                        reason = str(
                            data.get("reason") or "Operator triggered Transfer to Human"
                        )
                        res, dur = await asyncio.to_thread(
                            execute_tool_call,
                            self.session_state,
                            "escalate_to_human",
                            {"reason": reason, "urgency": "high"},
                        )
                        await self.bus.emit(
                            "tool_call_end",
                            {
                                "tool": "escalate_to_human",
                                "duration_ms": dur,
                                "ok": bool(res.get("ok")),
                                "result": res,
                            },
                        )
                        if res.get("ok"):
                            await self.bus.emit("handoff", res)
                            if self.active_live_session is not None:
                                try:
                                    await self.active_live_session.send_realtime_input(
                                        text="[System: Call is being transferred to a human specialist now. Briefly reassure the caller that a human advisor is joining with full context.]"
                                    )
                                except Exception:
                                    pass
                    elif msg_type == "barge_in_local":
                        await self.bus.emit("flush_audio", {"reason": "local_vad_barge_in"}, persist=False)
        except WebSocketDisconnect:
            self.stop_event.set()
        except Exception as exc:
            logger.warning("Browser receive loop error: %s", exc)
            self.stop_event.set()

    async def run(self) -> None:
        self._create_call_row()

        if not self.settings.has_gemini_credentials:
            await self.bus.emit(
                "status",
                {
                    "state": "error",
                    "detail": "GEMINI_API_KEY (or Vertex AI config) missing in .env. Use Replay Mode or add key.",
                },
            )
            await self.bus.emit(
                "error",
                {
                    "code": "MISSING_CREDENTIALS",
                    "message": "Cannot connect to Gemini Live API without GEMINI_API_KEY or Vertex AI credentials in .env. Use Replay Last Session or add your API key.",
                },
            )
            self._finalize_call_row()
            return

        client = build_genai_client()
        browser_task = asyncio.create_task(self._browser_receive_loop())
        reconnect_attempts = 0
        greeted = False

        try:
            await self.bus.emit(
                "status",
                {"state": "connecting", "detail": f"Connecting to {self.settings.gemini_live_model}..."},
            )

            while not self.stop_event.is_set() and reconnect_attempts < 10:
                try:
                    config = build_live_config(
                        mode=self.mode,
                        scenario=self.scenario,
                        resumption_handle=self.resumption_handle,
                    )
                    
                    # Add exponential backoff for reconnection attempts
                    if reconnect_attempts > 0:
                        backoff_delay = min(10, 2 ** reconnect_attempts)
                        logger.info(
                            "Reconnection attempt %d/10 after %.1f second delay",
                            reconnect_attempts + 1,
                            backoff_delay
                        )
                        await asyncio.sleep(backoff_delay)
                    
                    async with client.aio.live.connect(
                        model=self.settings.gemini_live_model, config=config
                    ) as live_session:
                        self.active_live_session = live_session
                        self.live_ready.set()
                        reconnect_attempts = 0
                        await self.bus.emit(
                            "status",
                            {
                                "state": "live",
                                "detail": f"Connected ({self.settings.gemini_live_model})",
                                "mode": self.mode,
                                "scenario": self.scenario,
                            },
                        )

                        if not greeted:
                            greeted = True
                            if self.scenario == "outbound_renewal":
                                prompt_text = (
                                    "[System: Outbound renewal call answered by Sunita Sharma. "
                                    "Speak first: 'Namaste, I am Saathi from Bima Saathi. Your policy BS-MOT-2025-4004 renews in 7 days. Would you like a renewal quote and payment link?']"
                                )
                            else:
                                prompt_text = (
                                    "[System: Call connected. Speak your short AI disclosure greeting now "
                                    "and ask how you can help.]"
                                )
                            await live_session.send_realtime_input(text=prompt_text)
                        elif self.session_state.is_verified():
                            await live_session.send_realtime_input(
                                text=f"[System Context Update: {self.session_state.memory_banner()}]"
                            )

                        reason = await self._gemini_receive_loop(live_session)
                        if reason == "stopped" or self.stop_event.is_set():
                            break
                        reconnect_attempts += 1
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    reconnect_attempts += 1
                    err_str = str(exc)
                    logger.warning(
                        "Gemini Live session error (attempt %d/10): %s", reconnect_attempts, exc
                    )
                    if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                        await self.bus.emit(
                            "rate_limit",
                            {"message": "Gemini API rate limit reached. Retrying with backoff or switch to Groq/Replay Mode."},
                        )
                    if self.stop_event.is_set() or reconnect_attempts >= 10:
                        break
                    
                    # Calculate exponential backoff delay
                    backoff_delay = min(15, 1 + (2 ** min(reconnect_attempts, 4)))
                    
                    await self.bus.emit(
                        "status",
                        {
                            "state": "reconnecting" if reconnect_attempts < 10 else "error",
                            "detail": f"Live connection interrupted ({exc.__class__.__name__}). Retrying ({reconnect_attempts}/10) in {backoff_delay:.0f}s...",
                        },
                    )
                    # Sleep handled at start of loop now
                finally:
                    self.active_live_session = None
                    self.live_ready.clear()

            if reconnect_attempts >= 10 and not self.stop_event.is_set():
                await self.bus.emit(
                    "error",
                    {
                        "code": "LIVE_SESSION_FAILED",
                        "message": "Gemini Live connection could not be maintained after 10 retries. Try Groq mode (/ws/call) or Replay mode.",
                    },
                )
        finally:
            self.stop_event.set()
            browser_task.cancel()
            try:
                await browser_task
            except asyncio.CancelledError:
                pass
            for t in list(self.side_tasks):
                t.cancel()
            self._finalize_call_row()
            try:
                summary = await generate_post_call_summary(self.call_id)
                await self.bus.emit("post_call_summary", summary, persist=True)
            except Exception as exc:
                logger.warning("Post-call summary error: %s", exc)
            await self.bus.emit("status", {"state": "ended", "detail": "Call ended"})
