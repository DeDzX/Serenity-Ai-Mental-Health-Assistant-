"""
History API Routes
===================

Provides endpoints for retrieving conversation and emotion history.

Endpoints:
  GET /api/history/{session_id}          — Get conversation history
  GET /api/history/{session_id}/emotions — Get emotion timeline
"""

from fastapi import APIRouter
from pydantic import BaseModel

from backend.modules.memory import memory_manager
from backend.modules.emotion import emotion_tracker

router = APIRouter(prefix="/api/history", tags=["history"])


class ConversationHistory(BaseModel):
    session_id: str
    messages: list[dict]
    message_count: int


class EmotionTimeline(BaseModel):
    session_id: str
    emotions: list[dict]
    trend: str | None


@router.get("/{session_id}", response_model=ConversationHistory)
async def get_conversation_history(session_id: str):
    """Get the conversation history for a session."""
    messages = memory_manager.short_term.get(session_id)
    return ConversationHistory(
        session_id=session_id,
        messages=messages,
        message_count=len(messages),
    )


@router.get("/{session_id}/emotions", response_model=EmotionTimeline)
async def get_emotion_timeline(session_id: str):
    """Get the emotion timeline for a session (for visualization)."""
    emotions = emotion_tracker.get_history(session_id)
    trend = emotion_tracker.get_trend(session_id)
    return EmotionTimeline(
        session_id=session_id,
        emotions=emotions,
        trend=trend,
    )
