"""WebSocket endpoint /ws/call for real-time voice-to-voice calls."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Query, WebSocket

from backend.app.live.gemini_live import LiveCallBridge

router = APIRouter(tags=["live"])


@router.websocket("/ws/call")
async def websocket_call(
    websocket: WebSocket,
    mode: str = Query(default="customer"),
    scenario: str = Query(default="inbound"),
) -> None:
    await websocket.accept()
    call_id = f"CALL-{uuid.uuid4().hex[:8].upper()}"
    bridge = LiveCallBridge(
        call_id=call_id, websocket=websocket, mode=mode, scenario=scenario
    )
    await bridge.run()
