"""
Core Pipeline Orchestrator
===========================

This is the central processing pipeline that ties all modules together.
Every user message flows through this pipeline:

  User Input
    → 1. Safety Filter (crisis detection, boundary enforcement)
    → 2. Emotion Detection (classify emotion + intensity)
    → 3. Memory Retrieval (short-term context + long-term FAISS search)
    → 4. Therapy Strategy Selection (CBT / DBT / Supportive)
    → 5. LLM Agent (generate response with full context)
    → 6. Confidence Scoring (evaluate response quality)
    → 7. Memory Update (store message + response)
    → 8. Profile Update (track emotion, increment stats)
    → Response to frontend

This module is the ONLY entry point for processing user messages.
Individual modules should NOT be called directly from routes.
"""

import time
import uuid
from dataclasses import dataclass, field
from typing import Optional

from backend.modules.safety import safety_filter, SafetyLevel
from backend.modules.emotion import emotion_detector, emotion_tracker
from backend.modules.memory import memory_manager
from backend.modules.therapy import therapy_selector
from backend.modules.agent import agent
from backend.modules.confidence import confidence_scorer
from backend.modules.profile import profile_manager


@dataclass
class PipelineResponse:
    """Complete response from the processing pipeline."""
    text: str
    emotion: str
    emotion_intensity: int
    sentiment_polarity: float
    secondary_emotions: list[str]
    therapy_strategy: str
    strategy_reason: str
    confidence: dict
    safety_level: str
    is_crisis: bool
    session_id: str
    resources: list[str] = field(default_factory=list)
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return {
            "text": self.text,
            "emotion": self.emotion,
            "emotion_intensity": self.emotion_intensity,
            "sentiment_polarity": self.sentiment_polarity,
            "secondary_emotions": self.secondary_emotions,
            "therapy_strategy": self.therapy_strategy,
            "strategy_reason": self.strategy_reason,
            "confidence": self.confidence,
            "safety_level": self.safety_level,
            "is_crisis": self.is_crisis,
            "session_id": self.session_id,
            "resources": self.resources,
            "timestamp": self.timestamp,
        }


class Pipeline:
    """
    Main processing pipeline. Orchestrates all modules in sequence.
    """

    # Track active sessions: session_id -> message_count
    _session_counts: dict[str, int] = {}

    async def process(
        self,
        user_message: str,
        session_id: str,
        user_id: str = "default",
    ) -> PipelineResponse:
        """
        Process a user message through the full pipeline.

        Args:
            user_message: The user's input text.
            session_id: Current session identifier.
            user_id: User identifier (for profile lookup).

        Returns:
            PipelineResponse with all metadata.
        """
        # Track session message count
        if session_id not in self._session_counts:
            self._session_counts[session_id] = 0

        session_msg_count = self._session_counts[session_id]

        # ── STEP 1: Safety Check ────────────────────────────────
        safety_result = safety_filter.check(user_message)

        # If critical/high crisis → return hardcoded safe response
        if safety_result.is_crisis and safety_result.response_override:
            # Still detect emotion for tracking
            emotion_result = emotion_detector.detect(user_message)
            emotion_tracker.record(session_id, emotion_result)

            # Update profile with this emotional data point
            profile = profile_manager.get(user_id)
            profile.record_emotion(emotion_result.primary_emotion, emotion_result.intensity)
            profile.increment_messages()

            return PipelineResponse(
                text=safety_result.response_override,
                emotion=emotion_result.primary_emotion,
                emotion_intensity=emotion_result.intensity,
                sentiment_polarity=emotion_result.sentiment_polarity,
                secondary_emotions=emotion_result.secondary_emotions,
                therapy_strategy="crisis_intervention",
                strategy_reason="Crisis detected — using hardcoded safe response",
                confidence={"overall": 1.0, "note": "Crisis response — maximum safety"},
                safety_level=safety_result.level.value,
                is_crisis=True,
                session_id=session_id,
                resources=safety_result.resources,
            )

        # ── STEP 2: Emotion Detection ──────────────────────────
        emotion_result = emotion_detector.detect(user_message)
        emotion_tracker.record(session_id, emotion_result)

        # ── STEP 3: Memory Retrieval ───────────────────────────
        memory_context = memory_manager.get_context(session_id, user_message)

        # ── STEP 4: Therapy Strategy Selection ─────────────────
        profile = profile_manager.get(user_id)
        emotion_trend = emotion_tracker.get_trend(session_id)
        dominant_emotion = emotion_tracker.get_dominant_emotion(session_id)

        strategy_result = therapy_selector.select(
            emotion=emotion_result.primary_emotion,
            intensity=emotion_result.intensity,
            emotion_trend=emotion_trend,
            dominant_emotion=dominant_emotion,
            user_preference=profile.preferred_strategy,
            session_message_count=session_msg_count,
        )

        # ── STEP 5: LLM Generation ────────────────────────────
        # Check if safety filter flagged a boundary violation (non-crisis)
        if safety_result.response_override:
            # Boundary violation (e.g., medical advice request)
            response_text = safety_result.response_override
        else:
            response_text = await agent.generate(
                user_message=user_message,
                strategy=strategy_result.strategy.value,
                user_profile=profile.get_profile_context(),
                short_term_memory=memory_context["short_term"],
                long_term_memory=memory_context["long_term"],
                emotion=emotion_result.primary_emotion,
                intensity=emotion_result.intensity,
                emotion_trend=emotion_trend or "",
            )

        # ── STEP 6: Confidence Scoring ─────────────────────────
        confidence = confidence_scorer.score(
            response_text=response_text,
            emotion=emotion_result.primary_emotion,
            emotion_intensity=emotion_result.intensity,
            strategy=strategy_result.strategy.value,
            memory_results_count=len(memory_context["short_term_raw"]),
            had_long_term_matches=len(memory_context["long_term_raw"]) > 0,
        )

        # ── STEP 7: Memory Update ─────────────────────────────
        memory_manager.add_user_message(
            session_id=session_id,
            text=user_message,
            emotion=emotion_result.primary_emotion,
            intensity=emotion_result.intensity,
        )
        memory_manager.add_assistant_message(
            session_id=session_id,
            text=response_text,
        )

        # ── STEP 8: Profile Update ─────────────────────────────
        profile.record_emotion(
            emotion_result.primary_emotion,
            emotion_result.intensity,
        )
        profile.increment_messages()

        # Increment session message count
        self._session_counts[session_id] = session_msg_count + 1

        # ── Build Response ─────────────────────────────────────
        resources = safety_result.resources if safety_result.should_inject_resources else []

        return PipelineResponse(
            text=response_text,
            emotion=emotion_result.primary_emotion,
            emotion_intensity=emotion_result.intensity,
            sentiment_polarity=emotion_result.sentiment_polarity,
            secondary_emotions=emotion_result.secondary_emotions,
            therapy_strategy=strategy_result.strategy.value,
            strategy_reason=strategy_result.reason,
            confidence=confidence.to_dict(),
            safety_level=safety_result.level.value,
            is_crisis=False,
            session_id=session_id,
            resources=resources,
        )

    def new_session(self) -> str:
        """Create a new session and return its ID."""
        session_id = str(uuid.uuid4())[:8]
        self._session_counts[session_id] = 0
        memory_manager.new_session(session_id)
        return session_id


# ── Module-level singleton ──────────────────────────────────────────
pipeline = Pipeline()
