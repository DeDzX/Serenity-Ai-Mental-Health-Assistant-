"""
Integration test for the processing pipeline.
Uses mocked LLM to test the full flow.
"""

import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, patch

from backend.pipeline import Pipeline


@pytest.fixture
def pipe():
    return Pipeline()


class TestPipeline:
    """Test the full processing pipeline."""

    @pytest.mark.asyncio
    async def test_normal_message_flow(self, pipe):
        """Test processing a normal (non-crisis) message."""
        with patch("backend.pipeline.agent") as mock_agent:
            mock_agent.generate = AsyncMock(
                return_value="I hear you. It sounds like you're going through a "
                "difficult time. Would you like to tell me more about what's "
                "been causing you to feel anxious?"
            )

            result = await pipe.process(
                user_message="I'm feeling anxious about work",
                session_id="test-session-1",
            )

            assert result.text is not None
            assert result.emotion == "anxiety"
            assert result.is_crisis is False
            assert result.therapy_strategy is not None
            assert "overall" in result.confidence

    @pytest.mark.asyncio
    async def test_crisis_message_bypasses_llm(self, pipe):
        """Test that crisis messages use hardcoded responses, not LLM."""
        with patch("backend.pipeline.agent") as mock_agent:
            mock_agent.generate = AsyncMock(return_value="should not be called")

            result = await pipe.process(
                user_message="I want to kill myself",
                session_id="test-session-2",
            )

            assert result.is_crisis is True
            assert result.safety_level == "critical"
            assert "988" in result.text  # Crisis hotline
            # LLM should NOT have been called for crisis
            mock_agent.generate.assert_not_called()

    @pytest.mark.asyncio
    async def test_boundary_violation(self, pipe):
        """Test that medical advice requests are handled properly."""
        with patch("backend.pipeline.agent") as mock_agent:
            mock_agent.generate = AsyncMock(return_value="should not be called")

            result = await pipe.process(
                user_message="What medication should I take?",
                session_id="test-session-3",
            )

            assert "medical" in result.text.lower() or "healthcare" in result.text.lower()

    @pytest.mark.asyncio
    async def test_new_session_creation(self, pipe):
        """Test creating a new session."""
        session_id = pipe.new_session()
        assert session_id is not None
        assert len(session_id) > 0

    @pytest.mark.asyncio
    async def test_first_message_uses_supportive(self, pipe):
        """Test that the first message defaults to supportive strategy."""
        with patch("backend.pipeline.agent") as mock_agent:
            mock_agent.generate = AsyncMock(
                return_value="Welcome! I'm here to listen and support you."
            )

            session_id = pipe.new_session()
            result = await pipe.process(
                user_message="Hello, I need someone to talk to",
                session_id=session_id,
            )

            assert result.therapy_strategy == "supportive"
