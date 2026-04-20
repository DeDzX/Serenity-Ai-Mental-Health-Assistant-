"""
Chat API Routes
================

Main chat endpoint for the frontend to communicate with the pipeline.

Endpoints:
  POST /api/chat          — Send a message, receive AI response + metadata
  POST /api/chat/session  — Create a new session
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

from backend.pipeline import pipeline

router = APIRouter(prefix="/api/chat", tags=["chat"])


# ── Request / Response Models ───────────────────────────────────────

class ChatRequest(BaseModel):
    """Incoming chat message from the frontend."""
    message: str = Field(..., min_length=1, max_length=5000)
    session_id: Optional[str] = None
    user_id: str = "default"


class ChatResponse(BaseModel):
    """Full response sent back to the frontend."""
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
    resources: list[str]
    timestamp: float


class NewSessionResponse(BaseModel):
    """Response when creating a new session."""
    session_id: str
    message: str


# ── Endpoints ───────────────────────────────────────────────────────

@router.post("/", response_model=ChatResponse)
async def send_message(request: ChatRequest):
    """
    Process a user message through the full AI pipeline.

    The pipeline:
      1. Safety check (crisis detection)
      2. Emotion detection
      3. Memory retrieval (short-term + long-term)
      4. Therapy strategy selection
      5. LLM response generation
      6. Confidence scoring
      7. Memory + profile update

    Returns the AI response with all metadata (emotion, strategy,
    confidence, safety level, etc.)
    """
    # Auto-create session if not provided
    session_id = request.session_id
    if not session_id:
        session_id = pipeline.new_session()

    try:
        result = await pipeline.process(
            user_message=request.message,
            session_id=session_id,
            user_id=request.user_id,
        )
        return ChatResponse(**result.to_dict())
    except Exception as e:
        print(f"[ERROR] Pipeline error: {e}")
        raise HTTPException(
            status_code=500,
            detail="An error occurred processing your message. Please try again.",
        )


@router.post("/session", response_model=NewSessionResponse)
async def create_session():
    """Create a new chat session."""
    session_id = pipeline.new_session()
    return NewSessionResponse(
        session_id=session_id,
        message="New session created. How are you feeling today?",
    )
