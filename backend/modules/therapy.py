"""
Therapy Strategy Selector Module
=================================

Selects the most appropriate therapeutic approach based on:
  - Current detected emotion
  - Emotion intensity
  - Session emotion history / trends
  - User profile preferences

Supported Strategies:
  1. CBT (Cognitive Behavioral Therapy)
     - Best for: anxiety, negative thought patterns, cognitive distortions
     - Approach: identify thoughts → challenge → reframe

  2. DBT (Dialectical Behavior Therapy)
     - Best for: emotional overwhelm, intense emotions, crisis-adjacent states
     - Approach: distress tolerance, emotional regulation, mindfulness

  3. Supportive
     - Best for: grief, loneliness, low intensity distress, first sessions
     - Approach: active listening, validation, empathetic reflection

The selector uses a rule-based system that can be upgraded to
ML-based selection in the future.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class TherapyStrategy(str, Enum):
    CBT = "cbt"
    DBT = "dbt"
    SUPPORTIVE = "supportive"


@dataclass
class StrategySelection:
    """Result of the strategy selection process."""
    strategy: TherapyStrategy
    reason: str
    confidence: float  # 0.0 - 1.0
    modifiers: list[str] = field(default_factory=list)  # Additional instructions

    def to_dict(self) -> dict:
        return {
            "strategy": self.strategy.value,
            "reason": self.reason,
            "confidence": round(self.confidence, 2),
            "modifiers": self.modifiers,
        }


# ── Strategy Selection Rules ────────────────────────────────────────
# Maps (emotion, intensity_range) → preferred strategy + reason

EMOTION_STRATEGY_MAP = {
    # Anxiety → CBT (thought challenging is highly effective for anxiety)
    "anxiety": {
        "default": TherapyStrategy.CBT,
        "high_intensity": TherapyStrategy.DBT,  # Very intense anxiety → DBT grounding
        "reason_default": "CBT is effective for managing anxious thoughts through cognitive restructuring",
        "reason_high": "Intense anxiety benefits from DBT grounding and distress tolerance techniques",
    },
    # Sadness → Supportive (validation first) or CBT (if cognitive distortions)
    "sadness": {
        "default": TherapyStrategy.SUPPORTIVE,
        "high_intensity": TherapyStrategy.SUPPORTIVE,
        "reason_default": "Sadness benefits from empathetic validation and supportive listening",
        "reason_high": "Deep sadness needs compassionate presence before cognitive work",
    },
    # Anger → CBT (identifying triggers and reframing)
    "anger": {
        "default": TherapyStrategy.CBT,
        "high_intensity": TherapyStrategy.DBT,
        "reason_default": "CBT helps identify anger triggers and develop healthier responses",
        "reason_high": "Intense anger benefits from DBT emotional regulation and distress tolerance",
    },
    # Fear → CBT (gradual exposure thinking) or DBT (if overwhelming)
    "fear": {
        "default": TherapyStrategy.CBT,
        "high_intensity": TherapyStrategy.DBT,
        "reason_default": "CBT helps challenge fear-based thinking patterns",
        "reason_high": "Overwhelming fear benefits from DBT grounding techniques",
    },
    # Loneliness → Supportive (connection and validation)
    "loneliness": {
        "default": TherapyStrategy.SUPPORTIVE,
        "high_intensity": TherapyStrategy.SUPPORTIVE,
        "reason_default": "Loneliness responds well to feeling heard and validated",
        "reason_high": "Deep loneliness needs compassionate connection above all",
    },
    # Shame / Guilt → CBT (challenge distorted self-beliefs)
    "shame": {
        "default": TherapyStrategy.CBT,
        "high_intensity": TherapyStrategy.DBT,
        "reason_default": "CBT helps challenge shame-based cognitive distortions",
        "reason_high": "Intense shame benefits from DBT self-compassion and radical acceptance",
    },
    "guilt": {
        "default": TherapyStrategy.CBT,
        "high_intensity": TherapyStrategy.SUPPORTIVE,
        "reason_default": "CBT helps evaluate guilt rationally and develop self-compassion",
        "reason_high": "Intense guilt needs validation before cognitive restructuring",
    },
    # Confusion → Supportive (clarity through reflection)
    "confusion": {
        "default": TherapyStrategy.SUPPORTIVE,
        "high_intensity": TherapyStrategy.SUPPORTIVE,
        "reason_default": "Confusion benefits from guided reflection and gentle exploration",
        "reason_high": "Deep confusion needs a safe space for gradual clarity",
    },
    # Joy / Love / Surprise → Supportive (reinforce positive)
    "joy": {
        "default": TherapyStrategy.SUPPORTIVE,
        "high_intensity": TherapyStrategy.SUPPORTIVE,
        "reason_default": "Positive emotions benefit from validation and reinforcement",
        "reason_high": "Celebrating joy strengthens resilience and positive patterns",
    },
    "love": {
        "default": TherapyStrategy.SUPPORTIVE,
        "high_intensity": TherapyStrategy.SUPPORTIVE,
        "reason_default": "Supportive approach to explore and validate positive connections",
        "reason_high": "Deep emotional connections benefit from empathetic reflection",
    },
    "surprise": {
        "default": TherapyStrategy.SUPPORTIVE,
        "high_intensity": TherapyStrategy.SUPPORTIVE,
        "reason_default": "Surprise benefits from processing and reflection",
        "reason_high": "Unexpected events need space for emotional processing",
    },
    # Neutral → Supportive (default conversational)
    "neutral": {
        "default": TherapyStrategy.SUPPORTIVE,
        "high_intensity": TherapyStrategy.SUPPORTIVE,
        "reason_default": "Neutral state benefits from open, exploratory conversation",
        "reason_high": "Open conversation to explore what's on the user's mind",
    },
}

# Intensity threshold for switching to "high_intensity" strategy
HIGH_INTENSITY_THRESHOLD = 7


class TherapySelector:
    """
    Selects the optimal therapy strategy based on current emotional state,
    session history, and user preferences.
    """

    def select(
        self,
        emotion: str,
        intensity: int,
        emotion_trend: Optional[str] = None,
        dominant_emotion: Optional[str] = None,
        user_preference: Optional[str] = None,
        session_message_count: int = 0,
    ) -> StrategySelection:
        """
        Select a therapy strategy.

        Args:
            emotion: Current detected emotion label.
            intensity: Current emotion intensity (1-10).
            emotion_trend: "improving", "declining", or "stable".
            dominant_emotion: Most frequent emotion in the session.
            user_preference: User's preferred strategy (from profile).
            session_message_count: Number of messages so far in the session.

        Returns:
            StrategySelection with chosen strategy and reasoning.
        """
        modifiers = []

        # ── 1. First message in session → always start supportive ──
        if session_message_count == 0:
            return StrategySelection(
                strategy=TherapyStrategy.SUPPORTIVE,
                reason="Starting with supportive approach to establish rapport",
                confidence=0.9,
                modifiers=["warm_greeting", "establish_rapport"],
            )

        # ── 2. User has a preference → honor it (with adjustment) ──
        if user_preference:
            try:
                preferred = TherapyStrategy(user_preference)
                return StrategySelection(
                    strategy=preferred,
                    reason=f"Using user's preferred strategy: {preferred.value}",
                    confidence=0.85,
                    modifiers=["user_preference"],
                )
            except ValueError:
                pass  # Invalid preference, continue with auto-selection

        # ── 3. Look up emotion in strategy map ──
        emotion_lower = emotion.lower()
        mapping = EMOTION_STRATEGY_MAP.get(emotion_lower, EMOTION_STRATEGY_MAP["neutral"])

        is_high = intensity >= HIGH_INTENSITY_THRESHOLD
        strategy = mapping["high_intensity"] if is_high else mapping["default"]
        reason = mapping["reason_high"] if is_high else mapping["reason_default"]
        confidence = 0.8

        # ── 4. Adjust based on trends ──
        if emotion_trend == "declining":
            # User is getting worse — consider switching to DBT
            if strategy == TherapyStrategy.CBT:
                modifiers.append("add_grounding_elements")
            modifiers.append("extra_validation")
            confidence -= 0.1

        elif emotion_trend == "improving":
            modifiers.append("reinforce_progress")
            confidence += 0.05

        # ── 5. Adjust based on dominant session emotion ──
        if dominant_emotion and dominant_emotion != emotion_lower:
            modifiers.append(f"session_theme:{dominant_emotion}")

        return StrategySelection(
            strategy=strategy,
            reason=reason,
            confidence=min(1.0, max(0.0, confidence)),
            modifiers=modifiers,
        )


# ── Module-level singleton ──────────────────────────────────────────
therapy_selector = TherapySelector()
