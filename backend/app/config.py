"""Application settings loaded from environment / .env."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Authentication (AI Studio OR Vertex AI)
    gemini_api_key: str = ""
    google_genai_use_vertexai: bool = False
    google_cloud_project: str = ""
    google_cloud_location: str = "asia-south1"

    # Groq API (primary: Whisper STT + Llama LLM)
    groq_api_key: str = ""
    groq_stt_model: str = "whisper-large-v3-turbo"  # 216x real-time
    groq_llm_model: str = "llama-3.1-8b-instant"   # 14,400 req/day free

    # Model identifiers
    gemini_live_model: str = "gemini-2.0-flash-live-001"
    gemini_text_model: str = "gemini-2.0-flash"
    gemini_embed_model: str = "gemini-embedding-001"

    # Live session configuration
    gemini_live_voice: str = "Aoede"
    gemini_live_api_version: str = "v1beta"
    enable_affective_dialog: bool = False
    enable_proactive_audio: bool = False
    live_silence_duration_ms: int = 1300
    live_prefix_padding_ms: int = 250

    # Optional real Gmail SMTP document delivery
    gmail_sender_email: str = ""
    gmail_app_password: str = ""

    # Storage paths
    database_path: str = "data/bima_saathi.db"
    kb_index_path: str = "data/kb_index.npz"
    kb_chunks_path: str = "data/kb_chunks.json"
    replays_dir: str = "data/replays"

    # Guardrail thresholds
    claim_approval_threshold_inr: float = 100_000.0
    undo_window_seconds: float = 120.0

    # Cost estimator pricing (USD per 1M tokens)
    price_live_text_input_per_1m: float = 0.50
    price_live_audio_input_per_1m: float = 3.00
    price_live_text_output_per_1m: float = 2.00
    price_live_audio_output_per_1m: float = 12.00
    price_analyzer_input_per_1m: float = 0.10
    price_analyzer_output_per_1m: float = 0.40
    price_embed_per_1m: float = 0.15
    usd_to_inr: float = 85.0
    human_agent_cost_per_call_inr: float = 145.0

    @property
    def has_gemini_credentials(self) -> bool:
        key = self.gemini_api_key.strip()
        if self.google_genai_use_vertexai:
            return bool(self.google_cloud_project.strip())
        return bool(key) and key != "your_gemini_api_key_here"

    @property
    def db_path(self) -> Path:
        p = Path(self.database_path)
        return p if p.is_absolute() else ROOT_DIR / p

    @property
    def kb_index(self) -> Path:
        p = Path(self.kb_index_path)
        return p if p.is_absolute() else ROOT_DIR / p

    @property
    def kb_chunks(self) -> Path:
        p = Path(self.kb_chunks_path)
        return p if p.is_absolute() else ROOT_DIR / p

    @property
    def replay_path(self) -> Path:
        p = Path(self.replays_dir)
        return p if p.is_absolute() else ROOT_DIR / p


@lru_cache
def get_settings() -> Settings:
    return Settings()
