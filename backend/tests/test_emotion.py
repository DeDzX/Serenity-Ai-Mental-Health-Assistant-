"""
Tests for the Emotion Detection Module
"""

import pytest
from backend.modules.emotion import EmotionDetector, EmotionTracker


@pytest.fixture
def detector():
    return EmotionDetector()


@pytest.fixture
def tracker():
    return EmotionTracker()


class TestEmotionDetection:
    """Test emotion classification from text."""

    def test_anxiety_detection(self, detector):
        result = detector.detect("I'm feeling really anxious about the presentation")
        assert result.primary_emotion == "anxiety"
        assert result.intensity >= 4

    def test_sadness_detection(self, detector):
        result = detector.detect("I feel so sad and depressed today")
        assert result.primary_emotion == "sadness"
        assert result.intensity >= 5

    def test_anger_detection(self, detector):
        result = detector.detect("I'm so angry and frustrated with everything")
        assert result.primary_emotion == "anger"

    def test_joy_detection(self, detector):
        result = detector.detect("I'm feeling really happy and grateful today")
        assert result.primary_emotion == "joy"

    def test_loneliness_detection(self, detector):
        result = detector.detect("I feel so lonely and isolated")
        assert result.primary_emotion == "loneliness"

    def test_neutral_detection(self, detector):
        result = detector.detect("The weather is okay today")
        # Should detect as neutral or very mild
        assert result.intensity <= 4

    def test_intense_sadness_high_intensity(self, detector):
        result = detector.detect("I'm absolutely devastated and shattered")
        assert result.primary_emotion == "sadness"
        assert result.intensity >= 7

    def test_mild_worry_low_intensity(self, detector):
        result = detector.detect("I'm a bit worried about tomorrow")
        assert result.intensity <= 5


class TestEmotionTracker:
    """Test emotion history tracking."""

    def test_record_and_retrieve(self, detector, tracker):
        result = detector.detect("I'm feeling anxious")
        tracker.record("session1", result)

        history = tracker.get_history("session1")
        assert len(history) == 1
        assert history[0]["primary_emotion"] == "anxiety"

    def test_empty_session(self, tracker):
        history = tracker.get_history("nonexistent")
        assert history == []

    def test_trend_analysis(self, detector, tracker):
        # Record improving emotions
        messages = [
            "I feel terrible and hopeless",
            "Still feeling pretty bad",
            "I guess I'm feeling a bit better",
            "Actually today was okay",
            "I'm starting to feel good",
        ]
        for msg in messages:
            result = detector.detect(msg)
            tracker.record("trend_test", result)

        trend = tracker.get_trend("trend_test")
        assert trend is not None  # Should have enough data for trend

    def test_dominant_emotion(self, detector, tracker):
        # Record mostly anxious messages
        for msg in ["I'm anxious", "feeling nervous", "so worried", "I'm okay"]:
            result = detector.detect(msg)
            tracker.record("dom_test", result)

        dominant = tracker.get_dominant_emotion("dom_test")
        assert dominant == "anxiety"
