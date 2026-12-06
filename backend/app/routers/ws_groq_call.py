"""WebSocket call handler using Groq (Whisper STT + Llama LLM + Browser TTS).

AI-DRIVEN CONVERSATION MODEL:
- AI initiates the conversation and speaks first
- AI listens to user input
- AI generates contextual responses based on insurance needs
- AI guides user through claim registration, policy lookup, surveyor scheduling
- Conversation flows naturally in Hindi, English, or Hinglish
- All claims and actions are persisted to database
"""
import asyncio
import base64
import json
import logging
import time
import uuid
from datetime import datetime, timedelta
import sqlite3

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from backend.app.config import get_settings
from backend.app.db.database import db_session
from backend.app.live.groq_pipeline import GroqPipeline, SYSTEM_PROMPT
from backend.app.tools.read_tools import verify_customer, search_knowledge

router = APIRouter()
logger = logging.getLogger(__name__)


def save_call_record(call_id: str, customer_id: int, policy_number: str, transcript: list, duration: float):
    """Save call record to database."""
    try:
        settings = get_settings_instance()
        conn = sqlite3.connect(settings.database_path)
        c = conn.cursor()
        
        # Create calls table if not exists
        c.execute("""
            CREATE TABLE IF NOT EXISTS calls (
                id TEXT PRIMARY KEY,
                customer_id INTEGER,
                policy_number TEXT,
                transcript TEXT,
                duration REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        c.execute(
            "INSERT INTO calls (id, customer_id, policy_number, transcript, duration) VALUES (?, ?, ?, ?, ?)",
            (call_id, customer_id or 0, policy_number, json.dumps(transcript), duration)
        )
        conn.commit()
        conn.close()
        logger.info(f"Call {call_id} saved to database")
    except Exception as e:
        logger.error(f"Error saving call: {e}")


def register_claim(call_id: str, policy_number: str, customer_name: str, claim_type: str, description: str):
    """Register a new claim in database."""
    try:
        settings = get_settings_instance()
        conn = sqlite3.connect(settings.database_path)
        c = conn.cursor()
        
        # Create claims table if not exists
        c.execute("""
            CREATE TABLE IF NOT EXISTS claims (
                id TEXT PRIMARY KEY,
                call_id TEXT,
                policy_number TEXT,
                customer_name TEXT,
                claim_type TEXT,
                description TEXT,
                status TEXT DEFAULT 'registered',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        claim_id = f"CLM-{uuid.uuid4().hex[:8].upper()}"
        c.execute(
            "INSERT INTO claims (id, call_id, policy_number, customer_name, claim_type, description) VALUES (?, ?, ?, ?, ?, ?)",
            (claim_id, call_id, policy_number, customer_name, claim_type, description)
        )
        conn.commit()
        conn.close()
        logger.info(f"Claim {claim_id} registered for policy {policy_number}")
        return claim_id
    except Exception as e:
        logger.error(f"Error registering claim: {e}")
        return None


def schedule_surveyor(call_id: str, policy_number: str, customer_name: str, preferred_date: str = None):
    """Schedule surveyor visit in database."""
    try:
        settings = get_settings_instance()
        conn = sqlite3.connect(settings.database_path)
        c = conn.cursor()
        
        # Create surveyor_bookings table if not exists
        c.execute("""
            CREATE TABLE IF NOT EXISTS surveyor_bookings (
                id TEXT PRIMARY KEY,
                call_id TEXT,
                policy_number TEXT,
                customer_name TEXT,
                scheduled_date TEXT,
                status TEXT DEFAULT 'scheduled',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # If no date provided, default to next business day at 11 AM
        if not preferred_date:
            next_date = datetime.now() + timedelta(days=1)
            if next_date.weekday() >= 5:  # Skip weekends
                next_date += timedelta(days=2)
            preferred_date = next_date.strftime("%Y-%m-%d 11:00")
        
        booking_id = f"SRV-{uuid.uuid4().hex[:8].upper()}"
        c.execute(
            "INSERT INTO surveyor_bookings (id, call_id, policy_number, customer_name, scheduled_date) VALUES (?, ?, ?, ?, ?)",
            (booking_id, call_id, policy_number, customer_name, preferred_date)
        )
        conn.commit()
        conn.close()
        logger.info(f"Surveyor booking {booking_id} scheduled for {preferred_date}")
        return booking_id
    except Exception as e:
        logger.error(f"Error scheduling surveyor: {e}")
        return None


def get_settings_instance():
    return get_settings()


# Global pipeline instance
pipeline: GroqPipeline | None = None


def init_pipeline():
    """Initialize Groq pipeline once at startup."""
    global pipeline
    settings = get_settings_instance()
    if not settings.groq_api_key:
        logger.warning("GROQ_API_KEY not set. Running in DEMO MODE (simulated responses).")
        # Create a demo pipeline that simulates responses
        pipeline = GroqPipeline(api_key="demo_mode", is_demo=True)
        return
    pipeline = GroqPipeline(settings.groq_api_key)
    logger.info("Groq pipeline initialized (Whisper + Llama 3.1 8B)")


class CallState:
    """Manages conversation state during a call."""
    
    def __init__(self, call_id: str):
        self.call_id = call_id
        self.customer_name = None
        self.customer_id = None
        self.policy_number = None
        self.customer_verified = False
        self.conversation_turns = 0
        self.transcript = []
        self.call_stage = "greeting"  # greeting → verification → inquiry → action
        self.start_time = time.time()
        
    def add_message(self, speaker: str, text: str):
        """Add message to transcript."""
        self.transcript.append({
            "speaker": speaker,
            "text": text,
            "timestamp": datetime.now().isoformat()
        })
        self.conversation_turns += 1
    
    def get_context(self) -> str:
        """Get conversation context for LLM prompt."""
        context = f"Call ID: {self.call_id}\n"
        if self.customer_name:
            context += f"Customer Name: {self.customer_name}\n"
        if self.policy_number:
            context += f"Policy: {self.policy_number}\n"
        if self.customer_verified:
            context += f"Status: VERIFIED\n"
        return context


@router.websocket("/ws/call")
async def websocket_call(websocket: WebSocket):
    """WebSocket handler for AI-driven voice calls via Groq.
    
    Flow:
    1. Browser connects
    2. AI sends greeting (browser will speak via TTS)
    3. Browser listens for user input (via Web Speech API)
    4. User speaks → browser sends text to backend
    5. Backend transcribes (if audio) or uses text directly
    6. Backend generates AI response with Groq Llama
    7. Backend sends response back (browser speaks it)
    8. Loop continues until end_call
    """
    await websocket.accept()
    call_id = f"CALL-{uuid.uuid4().hex[:8].upper()}"
    state = CallState(call_id)
    
    logger.info(f"=== Call {call_id} started ===")

    if not pipeline:
        logger.error(f"{call_id}: Pipeline not initialized")
        await websocket.send_json({
            "type": "error",
            "message": "Groq API not configured. Set GROQ_API_KEY in .env",
        })
        await websocket.close()
        return

    pipeline.reset_conversation()
    pipeline.call_id = call_id

    # System prompt for AI - speaks Hindi/Hinglish naturally
    system_prompt = SYSTEM_PROMPT

    try:
        # ============ PHASE 1: GREETING ============
        state.call_stage = "greeting"
        greeting = (
            "Namaste! Main hoon Saathi, aapka insurance assistant. "
            "Main aapka accident ya claim mein madad kar sakta hoon. "
            "Pehle aapka naam batayein?"
        )
        
        state.add_message("ai", greeting)
        
        # Send initial AI message for browser to speak
        await websocket.send_json({
            "type": "ai_speak",
            "text": greeting,
            "language": "hi-IN",
            "is_greeting": True
        })
        
        # Also send as transcript
        await websocket.send_json({
            "type": "transcript_line",
            "speaker": "ai",
            "text": greeting,
        })
        
        logger.info(f"{call_id}: AI greeting sent")

        # ============ MAIN CONVERSATION LOOP ============
        while True:
            try:
                # Wait for user message (with timeout)
                data = await asyncio.wait_for(
                    websocket.receive_text(), 
                    timeout=180  # 3 minute timeout
                )
                msg = json.loads(data)
                msg_type = msg.get("type")

                # ---- USER TEXT INPUT ----
                if msg_type == "user_text":
                    user_text = msg.get("text", "").strip()
                    if not user_text:
                        continue
                    
                    state.add_message("user", user_text)
                    logger.info(f"{call_id}: User said: {user_text}")

                    # Send user message to UI
                    await websocket.send_json({
                        "type": "transcript_line",
                        "speaker": "user",
                        "text": user_text,
                    })

                    # ---- EXTRACT CUSTOMER INFO ----
                    if not state.customer_name and not state.policy_number:
                        # First turn - extracting name and policy
                        words = user_text.split()
                        
                        # Simple heuristic: first capitalized word is likely a name
                        for w in words:
                            if w and w[0].isupper() and len(w) > 1:
                                state.customer_name = w
                                break
                        
                        # Look for policy number patterns (MOT-XXXX, etc)
                        for i, w in enumerate(words):
                            if w.upper() in ["MOT", "HLT", "TWO", "MOTOR"]:
                                # Policy found
                                policy_parts = []
                                for j in range(i, min(i+3, len(words))):
                                    policy_parts.append(words[j])
                                state.policy_number = "-".join(policy_parts)
                                break

                        # Verify customer if we have policy number
                        if state.policy_number and not state.customer_verified:
                            try:
                                result = verify_customer(
                                    state.policy_number, 
                                    dob_year=1990  # Placeholder
                                )
                                if result:
                                    state.customer_verified = True
                                    state.customer_id = result.get("customer_id")
                                    logger.info(f"{call_id}: ✓ Customer verified")
                                    
                                    await websocket.send_json({
                                        "type": "customer_verified",
                                        "customer_id": state.customer_id,
                                        "policy_number": state.policy_number,
                                        "customer_name": state.customer_name,
                                    })
                                    state.call_stage = "inquiry"
                            except Exception as e:
                                logger.debug(f"{call_id}: Verification lookup: {e}")

                    # ---- GENERATE AI RESPONSE ----
                    # Build conversation context
                    conversation_context = []
                    for turn in state.transcript[-10:]:  # Last 10 turns
                        conversation_context.append(
                            f"{turn['speaker'].upper()}: {turn['text']}"
                        )
                    
                    # Add customer context to system prompt
                    context_note = f"\n\nCURRENT CUSTOMER CONTEXT:\n{state.get_context()}"
                    full_system = SYSTEM_PROMPT + context_note
                    
                    # Generate response with Groq
                    ai_response = pipeline.generate_response(
                        user_text,
                        full_system,
                        max_tokens=200
                    )
                    
                    logger.info(f"{call_id}: AI response: {ai_response}")
                    state.add_message("ai", ai_response)

                    # ---- SEND AI RESPONSE BACK ----
                    await websocket.send_json({
                        "type": "ai_speak",
                        "text": ai_response,
                        "language": "hi-IN",  # Groq defaults to Hindi
                    })
                    
                    await websocket.send_json({
                        "type": "transcript_line",
                        "speaker": "ai",
                        "text": ai_response,
                    })

                    # ---- SPECIAL ACTIONS ----
                    # Detect if user wants to register claim
                    claim_keywords = ["claim", "accident", "crash", "damage", "file", "register"]
                    if any(kw in user_text.lower() for kw in claim_keywords):
                        if state.customer_verified:
                            # Register claim in database
                            claim_id = register_claim(
                                call_id=call_id,
                                policy_number=state.policy_number,
                                customer_name=state.customer_name,
                                claim_type="Motor",  # Default, could detect from context
                                description=user_text
                            )
                            if claim_id:
                                await websocket.send_json({
                                    "type": "action",
                                    "action_type": "claim_registered",
                                    "claim_id": claim_id,
                                    "policy_number": state.policy_number,
                                })
                                logger.info(f"{call_id}: Claim {claim_id} registered")

                    # Detect if user wants surveyor
                    surveyor_keywords = ["surveyor", "visit", "assessment", "inspect", "schedule", "time", "time slot"]
                    if any(kw in user_text.lower() for kw in surveyor_keywords):
                        if state.customer_verified:
                            booking_id = schedule_surveyor(
                                call_id=call_id,
                                policy_number=state.policy_number,
                                customer_name=state.customer_name
                            )
                            if booking_id:
                                await websocket.send_json({
                                    "type": "action",
                                    "action_type": "surveyor_booking",
                                    "booking_id": booking_id,
                                    "policy_number": state.policy_number,
                                })
                                logger.info(f"{call_id}: Surveyor booking {booking_id} created")

                # ---- AUDIO INPUT (Alternative) ----
                elif msg_type == "audio_base64":
                    audio_b64 = msg.get("data", "")
                    try:
                        audio_bytes = base64.b64decode(audio_b64)
                        logger.debug(f"{call_id}: Transcribing {len(audio_bytes)} bytes")
                        
                        # Transcribe with Groq
                        user_text = pipeline.transcribe_audio(audio_bytes)
                        logger.info(f"{call_id}: Transcribed: {user_text}")
                        
                        # Process as text input
                        state.add_message("user", user_text)
                        await websocket.send_json({
                            "type": "transcript_line",
                            "speaker": "user",
                            "text": user_text,
                        })
                        
                        # Generate response with context
                        context_note = f"\n\nCURRENT CUSTOMER CONTEXT:\n{state.get_context()}"
                        full_system = SYSTEM_PROMPT + context_note
                        
                        ai_response = pipeline.generate_response(
                            user_text,
                            full_system,
                            max_tokens=200
                        )
                        
                        state.add_message("ai", ai_response)
                        await websocket.send_json({
                            "type": "ai_speak",
                            "text": ai_response,
                            "language": "hi-IN",
                        })
                        
                        await websocket.send_json({
                            "type": "transcript_line",
                            "speaker": "ai",
                            "text": ai_response,
                        })
                        
                    except Exception as e:
                        logger.error(f"{call_id}: Transcription error: {e}")
                        await websocket.send_json({
                            "type": "error",
                            "message": f"Could not transcribe audio: {str(e)}"
                        })

                # ---- END CALL ----
                elif msg_type == "end_call":
                    logger.info(f"{call_id}: End call requested")
                    await websocket.send_json({"type": "call_ended"})
                    break

            except asyncio.TimeoutError:
                logger.info(f"{call_id}: Conversation timeout")
                await websocket.send_json({
                    "type": "timeout",
                    "message": "Call ended due to inactivity"
                })
                break

    except WebSocketDisconnect:
        logger.info(f"{call_id}: Client disconnected")
    except Exception as e:
        logger.error(f"{call_id}: Unexpected error: {e}", exc_info=True)
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except:
            pass
    finally:
        # Save call record to database
        duration = time.time() - state.start_time
        save_call_record(
            call_id=call_id,
            customer_id=state.customer_id,
            policy_number=state.policy_number,
            transcript=state.transcript,
            duration=duration
        )
        
        # Log call summary
        logger.info(
            f"=== Call {call_id} ended ===\n"
            f"  Duration: {duration:.1f}s\n"
            f"  Turns: {state.conversation_turns}\n"
            f"  Customer: {state.customer_name or 'Unknown'}\n"
            f"  Verified: {state.customer_verified}\n"
            f"  Stage: {state.call_stage}"
        )
