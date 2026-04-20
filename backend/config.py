"""
Configuration module for the Adaptive Mental Health AI Assistant.

Loads settings from environment variables with sensible defaults.
All configuration is centralized here for easy modification.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file from project root
load_dotenv(Path(__file__).parent.parent / ".env")


class Config:
    """Central configuration class."""

    # ── API Keys ──────────────────────────────────────────────
    OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"

    # ── LLM Settings ─────────────────────────────────────────
    LLM_MODEL: str = os.getenv("LLM_MODEL", "openai/gpt-4o-mini")
    LLM_TEMPERATURE: float = 0.7
    LLM_MAX_TOKENS: int = 1024

    # ── Server ────────────────────────────────────────────────
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    DEBUG: bool = os.getenv("DEBUG", "true").lower() == "true"

    # ── Memory ────────────────────────────────────────────────
    SHORT_TERM_MEMORY_SIZE: int = int(os.getenv("SHORT_TERM_MEMORY_SIZE", "20"))
    LONG_TERM_TOP_K: int = int(os.getenv("LONG_TERM_TOP_K", "5"))
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    # ── Paths ─────────────────────────────────────────────────
    BASE_DIR: Path = Path(__file__).parent
    DATA_DIR: Path = BASE_DIR / "data"
    MEMORY_DIR: Path = DATA_DIR / "memory"
    PROFILES_DIR: Path = DATA_DIR / "profiles"
    SESSIONS_DIR: Path = DATA_DIR / "sessions"

    @classmethod
    def ensure_dirs(cls):
        """Create all required data directories."""
        for d in [cls.DATA_DIR, cls.MEMORY_DIR, cls.PROFILES_DIR, cls.SESSIONS_DIR]:
            d.mkdir(parents=True, exist_ok=True)

    @classmethod
    def validate(cls):
        """Validate that critical config values are set."""
        if not cls.OPENROUTER_API_KEY:
            print("[WARNING] OPENROUTER_API_KEY is not set. LLM calls will fail.")
            print("   Copy .env.example to .env and add your key.")


# Run on import
Config.ensure_dirs()
Config.validate()
