"""
User Profile Manager Module
============================

Manages persistent user profiles that track:
  - Preferred name / greeting
  - Emotion patterns over time
  - Preferred therapy strategy
  - Session count and engagement metrics
  - Recurring themes / topics

Profiles are stored as JSON files in the data/profiles/ directory.
Each user gets a profile identified by user_id (defaults to "default"
for single-user local deployments).
"""

import json
import time
from collections import Counter
from pathlib import Path
from typing import Optional

from backend.config import Config


class UserProfile:
    """
    Manages a single user's profile data.
    Automatically persists to disk on each update.
    """

    def __init__(self, user_id: str = "default"):
        self.user_id = user_id
        self._path = Config.PROFILES_DIR / f"{user_id}.json"
        self._data = self._load()

    def _load(self) -> dict:
        """Load profile from disk, or create default."""
        if self._path.exists():
            try:
                with open(self._path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass

        return {
            "user_id": self.user_id,
            "preferred_name": None,
            "created_at": time.time(),
            "last_active": time.time(),
            "total_sessions": 0,
            "total_messages": 0,
            "preferred_strategy": None,
            "emotion_history": [],        # [{emotion, intensity, timestamp}]
            "recurring_themes": [],       # detected from conversations
            "session_summaries": [],      # brief summary per session
        }

    def _save(self):
        """Persist profile to disk."""
        try:
            with open(self._path, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2)
        except Exception as e:
            print(f"[WARNING] Failed to save profile: {e}")

    # ── Getters ──────────────────────────────────────────────────

    @property
    def preferred_name(self) -> Optional[str]:
        return self._data.get("preferred_name")

    @property
    def preferred_strategy(self) -> Optional[str]:
        return self._data.get("preferred_strategy")

    @property
    def total_sessions(self) -> int:
        return self._data.get("total_sessions", 0)

    @property
    def total_messages(self) -> int:
        return self._data.get("total_messages", 0)

    @property
    def emotion_history(self) -> list[dict]:
        return self._data.get("emotion_history", [])

    def get_summary(self) -> dict:
        """Get a summary of the user profile for display or LLM context."""
        emotion_counts = Counter(
            e["emotion"] for e in self._data.get("emotion_history", [])
        )
        top_emotions = emotion_counts.most_common(3)

        return {
            "preferred_name": self.preferred_name,
            "total_sessions": self.total_sessions,
            "total_messages": self.total_messages,
            "preferred_strategy": self.preferred_strategy,
            "top_emotions": [{"emotion": e, "count": c} for e, c in top_emotions],
            "recurring_themes": self._data.get("recurring_themes", []),
            "last_active": self._data.get("last_active"),
        }

    # ── Updaters ─────────────────────────────────────────────────

    def set_name(self, name: str):
        """Set the user's preferred name."""
        self._data["preferred_name"] = name
        self._save()

    def set_preferred_strategy(self, strategy: str):
        """Set the user's preferred therapy strategy."""
        self._data["preferred_strategy"] = strategy
        self._save()

    def record_emotion(self, emotion: str, intensity: int):
        """Record an emotion data point to the profile's history."""
        self._data["emotion_history"].append({
            "emotion": emotion,
            "intensity": intensity,
            "timestamp": time.time(),
        })
        # Keep last 500 emotion entries to prevent unbounded growth
        if len(self._data["emotion_history"]) > 500:
            self._data["emotion_history"] = self._data["emotion_history"][-500:]
        self._save()

    def increment_messages(self):
        """Increment the total message count."""
        self._data["total_messages"] = self._data.get("total_messages", 0) + 1
        self._data["last_active"] = time.time()
        self._save()

    def start_new_session(self):
        """Record a new session starting."""
        self._data["total_sessions"] = self._data.get("total_sessions", 0) + 1
        self._data["last_active"] = time.time()
        self._save()

    def add_theme(self, theme: str):
        """Add a recurring theme to the profile."""
        themes = self._data.get("recurring_themes", [])
        if theme not in themes:
            themes.append(theme)
            # Keep max 20 themes
            self._data["recurring_themes"] = themes[-20:]
            self._save()

    def get_profile_context(self) -> str:
        """
        Format the user profile as context for the LLM prompt.
        This helps the assistant personalize its responses.
        """
        parts = []

        if self.preferred_name:
            parts.append(f"User's preferred name: {self.preferred_name}")

        parts.append(f"Total sessions: {self.total_sessions}")
        parts.append(f"Total messages exchanged: {self.total_messages}")

        # Top emotions
        emotion_counts = Counter(
            e["emotion"] for e in self._data.get("emotion_history", [])
        )
        if emotion_counts:
            top = emotion_counts.most_common(3)
            top_str = ", ".join(f"{e} ({c}x)" for e, c in top)
            parts.append(f"Most frequent emotions: {top_str}")

        # Recurring themes
        themes = self._data.get("recurring_themes", [])
        if themes:
            parts.append(f"Recurring themes: {', '.join(themes[-5:])}")

        if self.preferred_strategy:
            parts.append(f"Preferred approach: {self.preferred_strategy}")

        if not parts:
            return "New user — no profile data yet."

        return "\n".join(parts)


class ProfileManager:
    """Manages multiple user profiles (singleton pattern)."""

    def __init__(self):
        self._profiles: dict[str, UserProfile] = {}

    def get(self, user_id: str = "default") -> UserProfile:
        """Get or create a user profile."""
        if user_id not in self._profiles:
            self._profiles[user_id] = UserProfile(user_id)
        return self._profiles[user_id]


# ── Module-level singleton ──────────────────────────────────────────
profile_manager = ProfileManager()
