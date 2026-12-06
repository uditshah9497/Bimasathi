"""Typed JSON event emitter + SQLite persistence + replay recording."""

from __future__ import annotations

import json
import time
from typing import Any

from fastapi import WebSocket

from backend.app.db.database import db_session
from backend.app.live.replay import SessionReplayRecorder
from backend.app.logging_utils import get_logger

logger = get_logger(__name__)


class CallEventBus:
    def __init__(
        self,
        call_id: str,
        websocket: WebSocket,
        recorder: SessionReplayRecorder | None = None,
    ):
        self.call_id = call_id
        self.ws = websocket
        self.recorder = recorder

    async def emit(
        self, event_type: str, payload: dict[str, Any], persist: bool = True
    ) -> None:
        msg = {
            "type": event_type,
            "ts_ms": int(time.time() * 1000),
            "call_id": self.call_id,
            **payload,
        }
        if self.recorder is not None:
            self.recorder.record_event(msg)
        try:
            await self.ws.send_text(json.dumps(msg, ensure_ascii=False))
        except Exception:
            pass
        if persist:
            try:
                with db_session() as conn:
                    conn.execute(
                        "INSERT INTO events (call_id, event_type, payload_json) VALUES (?, ?, ?)",
                        (self.call_id, event_type, json.dumps(payload, ensure_ascii=False)),
                    )
            except Exception as exc:
                logger.warning("Event persist failed: %s", exc)
