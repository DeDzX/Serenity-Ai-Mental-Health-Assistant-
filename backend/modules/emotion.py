"""
Emotion Detection Module
========================

Detects the user's emotional state from their message using:
  1. Keyword/pattern-based classification (primary)
  2. TextBlob sentiment polarity (secondary signal)

Tracks emotions over time for each session to enable:
  - Emotion timeline visualization
  - Therapy strategy adaptation
  - Trend detection (improving / declining)

Emotion Categories:
  joy, sadness, anger, fear, anxiety, disgust, surprise, love,
  confusion, shame, guilt, loneliness, neutral

Each detection returns an EmotionResult with:
  - Primary emotion label
  - Intensity (1-10)
  - Sentiment polarity (-1 to 1)
  - Secondary emotions detected
"""

import re
import time
from dataclasses import dataclass, field
from typing import Optional

from textblob import TextBlob


@dataclass
class EmotionResult:
    """Result of emotion detection on a user message."""
    primary_emotion: str
    intensity: int  # 1-10 scale
    sentiment_polarity: float  # -1.0 to 1.0
    secondary_emotions: list[str] = field(default_factory=list)
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return {
            "primary_emotion": self.primary_emotion,
            "intensity": self.intensity,
            "sentiment_polarity": round(self.sentiment_polarity, 3),
            "secondary_emotions": self.secondary_emotions,
            "timestamp": self.timestamp,
        }


# ── Emotion Keyword Lexicon ─────────────────────────────────────────
# Each emotion has keywords grouped by intensity tier:
#   - mild (intensity 2-4)
#   - moderate (intensity 5-7)
#   - intense (intensity 8-10)
# This allows graduated intensity scoring based on word choice.

EMOTION_LEXICON = {
    "sadness": {
        "mild": [
            "sad", "down", "unhappy", "blue", "low", "disappointed",
            "bummed", "gloomy", "meh",
        ],
        "moderate": [
            "depressed", "miserable", "heartbroken", "grieving", "sorrowful",
            "crying", "tearful", "empty", "numb",
        ],
        "intense": [
            "devastated", "shattered", "destroyed", "crushed", "broken",
            "despair", "anguish", "suicidal", "hopeless", "worthless",
        ],
    },
    "anxiety": {
        "mild": [
            "worried", "nervous", "uneasy", "restless", "tense",
            "stressed", "on edge",
        ],
        "moderate": [
            "anxious", "overwhelmed", "dread", "panicky", "spiraling",
            "racing thoughts", "can't breathe",
        ],
        "intense": [
            "panic", "terror", "hyperventilating", "panic attack",
            "paralyzed with fear", "losing my mind",
        ],
    },
    "anger": {
        "mild": [
            "annoyed", "irritated", "frustrated", "bothered", "irked",
        ],
        "moderate": [
            "angry", "mad", "furious", "pissed", "resentful", "bitter",
            "fed up", "hostile",
        ],
        "intense": [
            "enraged", "livid", "seething", "explosive", "hateful",
            "want to scream", "rage",
        ],
    },
    "fear": {
        "mild": [
            "scared", "afraid", "apprehensive", "hesitant", "timid",
        ],
        "moderate": [
            "frightened", "fearful", "alarmed", "intimidated",
        ],
        "intense": [
            "terrified", "petrified", "horrified", "paralyzed",
        ],
    },
    "joy": {
        "mild": [
            "happy", "glad", "pleased", "content", "okay", "fine",
            "good", "alright", "nice",
        ],
        "moderate": [
            "excited", "grateful", "thankful", "hopeful", "joyful",
            "cheerful", "wonderful", "great", "amazing",
        ],
        "intense": [
            "ecstatic", "elated", "overjoyed", "euphoric", "blissful",
            "thrilled", "incredible",
        ],
    },
    "loneliness": {
        "mild": [
            "lonely", "alone", "isolated", "disconnected",
        ],
        "moderate": [
            "abandoned", "left out", "excluded", "forgotten", "invisible",
            "no one cares", "nobody understands",
        ],
        "intense": [
            "completely alone", "utterly isolated", "no one in the world",
        ],
    },
    "shame": {
        "mild": [
            "embarrassed", "awkward", "self-conscious",
        ],
        "moderate": [
            "ashamed", "humiliated", "pathetic", "disgraceful",
        ],
        "intense": [
            "mortified", "disgusting", "unforgivable",
        ],
    },
    "guilt": {
        "mild": [
            "guilty", "sorry", "regret",
        ],
        "moderate": [
            "remorseful", "blame myself", "my fault", "should have",
        ],
        "intense": [
            "unforgivable", "ruined everything", "destroy everyone",
        ],
    },
    "confusion": {
        "mild": [
            "confused", "unsure", "lost", "uncertain", "don't know",
        ],
        "moderate": [
            "overwhelmed", "can't figure out", "no idea", "stuck",
        ],
        "intense": [
            "completely lost", "nothing makes sense", "falling apart",
        ],
    },
    "love": {
        "mild": ["caring", "fond", "warm"],
        "moderate": ["love", "adore", "cherish", "devoted"],
        "intense": ["deeply in love", "soulmate", "unconditional"],
    },
    "surprise": {
        "mild": ["surprised", "unexpected"],
        "moderate": ["shocked", "stunned", "astonished"],
        "intense": ["mind-blown", "speechless", "unbelievable"],
    },
}

# Intensity ranges for each tier
INTENSITY_RANGES = {
    "mild": (2, 4),
    "moderate": (5, 7),
    "intense": (8, 10),
}


class EmotionDetector:
    """
    Detects emotions from text using keyword matching + sentiment analysis.

    Usage:
        detector = EmotionDetector()
        result = detector.detect("I'm feeling really anxious today")
        print(result.primary_emotion)   # "anxiety"
        print(result.intensity)         # 5-7
    """

    def __init__(self):
        # Pre-compile keyword patterns for each emotion and tier
        self._patterns: dict[str, dict[str, list[re.Pattern]]] = {}
        for emotion, tiers in EMOTION_LEXICON.items():
            self._patterns[emotion] = {}
            for tier, keywords in tiers.items():
                self._patterns[emotion][tier] = [
                    re.compile(r"\b" + re.escape(kw) + r"\b", re.IGNORECASE)
                    for kw in keywords
                ]

    def detect(self, text: str) -> EmotionResult:
        """
        Detect emotions in the given text.

        Args:
            text: User's message text.

        Returns:
            EmotionResult with primary emotion, intensity, and metadata.
        """
        text_clean = " ".join(text.split())

        # 1. Keyword-based detection: score each emotion
        emotion_scores: dict[str, tuple[int, int]] = {}  # emotion -> (max_intensity, match_count)

        for emotion, tiers in self._patterns.items():
            max_intensity = 0
            match_count = 0
            for tier, patterns in tiers.items():
                low, high = INTENSITY_RANGES[tier]
                for pattern in patterns:
                    if pattern.search(text_clean):
                        mid = (low + high) // 2
                        if mid > max_intensity:
                            max_intensity = mid
                        match_count += 1

            if match_count > 0:
                emotion_scores[emotion] = (max_intensity, match_count)

        # 2. Sentiment analysis as secondary signal
        blob = TextBlob(text_clean)
        polarity = blob.sentiment.polarity  # -1 to 1

        # 3. Determine primary emotion
        if emotion_scores:
            # Sort by (intensity DESC, match_count DESC)
            sorted_emotions = sorted(
                emotion_scores.items(),
                key=lambda x: (x[1][0], x[1][1]),
                reverse=True,
            )
            primary = sorted_emotions[0][0]
            intensity = sorted_emotions[0][1][0]

            # Adjust intensity based on sentiment polarity alignment
            # If sentiment aligns with the emotion direction, boost intensity
            if primary in ("sadness", "anger", "fear", "anxiety", "loneliness", "shame", "guilt"):
                if polarity < -0.3:
                    intensity = min(10, intensity + 1)
            elif primary in ("joy", "love"):
                if polarity > 0.3:
                    intensity = min(10, intensity + 1)

            secondary = [e for e, _ in sorted_emotions[1:4]]  # Top 3 secondary
        else:
            # No keyword matches — use sentiment only
            if polarity > 0.3:
                primary = "joy"
                intensity = int(3 + polarity * 4)  # 3-7 range
            elif polarity < -0.3:
                primary = "sadness"
                intensity = int(3 + abs(polarity) * 4)
            else:
                primary = "neutral"
                intensity = 1

            secondary = []

        return EmotionResult(
            primary_emotion=primary,
            intensity=min(10, max(1, intensity)),
            sentiment_polarity=polarity,
            secondary_emotions=secondary,
        )


# ── Session Emotion Tracker ─────────────────────────────────────────

class EmotionTracker:
    """
    Tracks emotion history per session for trend analysis
    and emotion timeline visualization.
    """

    def __init__(self):
        # session_id -> list of EmotionResult dicts
        self._history: dict[str, list[dict]] = {}

    def record(self, session_id: str, emotion: EmotionResult):
        """Record an emotion detection result for a session."""
        if session_id not in self._history:
            self._history[session_id] = []
        self._history[session_id].append(emotion.to_dict())

    def get_history(self, session_id: str) -> list[dict]:
        """Get emotion history for a session."""
        return self._history.get(session_id, [])

    def get_trend(self, session_id: str) -> Optional[str]:
        """
        Analyze the emotional trend for a session.

        Returns:
            "improving" | "declining" | "stable" | None
        """
        history = self._history.get(session_id, [])
        if len(history) < 3:
            return None

        # Look at last 5 entries
        recent = history[-5:]
        polarities = [e["sentiment_polarity"] for e in recent]

        # Simple trend: compare average of first half vs second half
        mid = len(polarities) // 2
        first_avg = sum(polarities[:mid]) / mid
        second_avg = sum(polarities[mid:]) / (len(polarities) - mid)

        diff = second_avg - first_avg
        if diff > 0.15:
            return "improving"
        elif diff < -0.15:
            return "declining"
        return "stable"

    def get_dominant_emotion(self, session_id: str, last_n: int = 5) -> Optional[str]:
        """Get the most frequent emotion in the last N messages."""
        history = self._history.get(session_id, [])
        if not history:
            return None

        recent = history[-last_n:]
        counts: dict[str, int] = {}
        for entry in recent:
            e = entry["primary_emotion"]
            counts[e] = counts.get(e, 0) + 1

        return max(counts, key=counts.get)


# ── Module-level singletons ─────────────────────────────────────────
emotion_detector = EmotionDetector()
emotion_tracker = EmotionTracker()
