"""
Profile API Routes
===================

Endpoints for viewing and updating user profiles.

Endpoints:
  GET  /api/profile             — Get user profile summary
  PUT  /api/profile/name        — Update preferred name
  PUT  /api/profile/strategy    — Update preferred strategy
  GET  /api/profile/emotions    — Get full emotion history from profile
"""

from fastapi import APIRouter
from pydantic import BaseModel, Field
from typing import Optional

from backend.modules.profile import profile_manager

router = APIRouter(prefix="/api/profile", tags=["profile"])


class ProfileSummary(BaseModel):
    preferred_name: Optional[str]
    total_sessions: int
    total_messages: int
    preferred_strategy: Optional[str]
    top_emotions: list[dict]
    recurring_themes: list[str]
    last_active: Optional[float]


class NameUpdate(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)


class StrategyUpdate(BaseModel):
    strategy: str = Field(..., pattern="^(cbt|dbt|supportive)$")


@router.get("/", response_model=ProfileSummary)
async def get_profile(user_id: str = "default"):
    """Get the user's profile summary."""
    profile = profile_manager.get(user_id)
    return ProfileSummary(**profile.get_summary())


@router.put("/name")
async def update_name(data: NameUpdate, user_id: str = "default"):
    """Update the user's preferred name."""
    profile = profile_manager.get(user_id)
    profile.set_name(data.name)
    return {"status": "ok", "name": data.name}


@router.put("/strategy")
async def update_strategy(data: StrategyUpdate, user_id: str = "default"):
    """Update the user's preferred therapy strategy."""
    profile = profile_manager.get(user_id)
    profile.set_preferred_strategy(data.strategy)
    return {"status": "ok", "strategy": data.strategy}


@router.get("/emotions")
async def get_emotion_history(user_id: str = "default"):
    """Get the full emotion history from the user's profile."""
    profile = profile_manager.get(user_id)
    return {
        "user_id": user_id,
        "emotions": profile.emotion_history,
        "total": len(profile.emotion_history),
    }
