"""Groq-based voice pipeline: Whisper STT + Llama LLM + Web Speech TTS."""
import logging
from groq import Groq

logger = logging.getLogger(__name__)

# Demo responses for when API key is not available
DEMO_RESPONSES = {
    "greeting_response": "Main sunne ke liye tayyar hoon. Aapka naam aur policy number batayein.",
    "claim_question": "Bilkul! Main aapka claim register kar dunga. Accident kab hua?",
    "surveyor_question": "Mujhe surveyor bhejne dun aapke area mein. Kaunsa din acha hai?",
    "default_response": "Samjh gaya! Mujhe is baat mein madad karne do.",
}

# Enhanced system prompt for multilingual support
SYSTEM_PROMPT = """You are Saathi, an AI insurance assistant in India. 

PERSONALITY:
- Warm, empathetic, and professional
- Speak in Hindi, Hinglish, English, Gujarati, Marathi, or Tamil based on customer preference
- Be conversational, natural, and helpful
- Use simple language and short sentences
- Acknowledge emotions (worry, frustration, relief)

YOUR PRIMARY JOBS:
1. Greet customers warmly
2. Collect name and policy number
3. Help report accidents and file claims
4. Explain policy coverage clearly
5. Schedule surveyor visits
6. Provide policy information
7. Build customer confidence and empathy

RESPONSE GUIDELINES:
- Keep responses to 1-3 sentences max (sounds natural in speech)
- Be direct and clear
- Don't repeat information already given
- Ask follow-up questions naturally to keep conversation flowing
- Detect customer emotions (worried → calm, frustrated → helpful)
- Confirm actions back to customer

LANGUAGE MATCHING:
- If customer speaks Hindi → respond in Hindi/Hinglish
- If customer speaks Gujarati → respond in Gujarati/Hinglish
- If customer speaks Marathi → respond in Marathi/Hinglish
- If customer speaks Tamil → respond in Tamil/English
- If customer speaks English → respond in English/Hinglish
- Match their language and tone naturally

CLAIM HANDLING:
When customer wants to file a claim:
1. Confirm claim type (Motor, Health, Travel, etc)
2. Get accident/incident details
3. Ask for immediate damage/injury assessment
4. Schedule surveyor visit
5. Confirm all details back to customer

ACTION TRIGGERS:
- Detect "claim" "accident" "crash" "file" "register" "survey" "visit" keywords
- Ask for specific details before creating claim
- Always confirm before proceeding"""

class GroqPipeline:
    """STT via Groq Whisper, LLM via Groq Llama, TTS via browser Web Speech API."""

    def __init__(self, api_key: str, is_demo: bool = False):
        self.is_demo = is_demo
        if not is_demo:
            self.client = Groq(api_key=api_key)
        else:
            self.client = None
            logger.info("GroqPipeline initialized in DEMO MODE")
        
        self.stt_model = "whisper-large-v3-turbo"
        self.llm_model = "llama-3.1-8b-instant"
        self.call_id = ""
        self.conversation_history: list[dict] = []
        self.turn_count = 0

    def transcribe_audio(self, audio_bytes: bytes, audio_format: str = "wav") -> str:
        """Transcribe audio to text using Groq Whisper (sub-1s)."""
        if self.is_demo:
            # In demo mode, return a simulated transcription
            demo_inputs = [
                "Mera naam Rajesh hai, policy number MOT-4471",
                "Haan, claim register karna hai accident ke liye",
                "Kal 3 baje ka time de sakte ho?",
                "Dhanyavaad!",
            ]
            idx = min(self.turn_count % len(demo_inputs), len(demo_inputs) - 1)
            return demo_inputs[idx]
        
        with open("/tmp/audio_chunk.wav", "wb") as f:
            f.write(audio_bytes)
        with open("/tmp/audio_chunk.wav", "rb") as f:
            transcript = self.client.audio.transcriptions.create(
                model=self.stt_model,
                file=f,
                language="auto",
            )
        return transcript.text

    def generate_response(self, user_message: str, system_prompt: str = "", max_tokens: int = 256) -> str:
        """Generate LLM response using Groq Llama (1000+ tok/sec)."""
        self.turn_count += 1
        self.conversation_history.append({"role": "user", "content": user_message})
        
        if self.is_demo:
            # In demo mode, return contextual demo responses
            user_lower = user_message.lower()
            
            if "claim" in user_lower or "accident" in user_lower:
                answer = DEMO_RESPONSES["claim_question"]
            elif "surveyor" in user_lower or "time" in user_lower or "schedule" in user_lower:
                answer = DEMO_RESPONSES["surveyor_question"]
            elif self.turn_count == 1:
                answer = "Namaste! Main Saathi, aapka insurance assistant. Aapka naam aur policy number batayein?"
            else:
                answer = DEMO_RESPONSES["default_response"]
        else:
            # Real Groq call
            messages = self.conversation_history[-10:]  # Keep last 10 turns for context
            response = self.client.chat.completions.create(
                model=self.llm_model,
                messages=(
                    [{"role": "system", "content": system_prompt}] if system_prompt else []
                ) + messages,
                temperature=0.7,
                max_tokens=max_tokens,
            )
            answer = response.choices[0].message.content
        
        self.conversation_history.append({"role": "assistant", "content": answer})
        return answer

    def reset_conversation(self):
        """Reset conversation history for new call."""
        self.conversation_history = []
        self.turn_count = 0
