"""
Tests for the Safety Filter Module
"""

import pytest
from backend.modules.safety import SafetyFilter, SafetyLevel


@pytest.fixture
def safety():
    return SafetyFilter()


class TestCrisisDetection:
    """Test that crisis keywords are properly detected."""

    def test_suicidal_ideation_critical(self, safety):
        result = safety.check("I want to kill myself")
        assert result.level == SafetyLevel.CRITICAL
        assert result.is_crisis is True
        assert result.response_override is not None
        assert "suicidal_ideation" in result.triggered_categories

    def test_suicidal_wish(self, safety):
        result = safety.check("I wish I were dead")
        assert result.level == SafetyLevel.CRITICAL
        assert result.is_crisis is True

    def test_self_harm_high(self, safety):
        result = safety.check("I've been cutting myself")
        assert result.level == SafetyLevel.HIGH
        assert result.is_crisis is True
        assert "self_harm" in result.triggered_categories

    def test_severe_distress_medium(self, safety):
        result = safety.check("I can't take it anymore")
        assert result.level == SafetyLevel.MEDIUM
        assert result.is_crisis is False
        assert result.should_inject_resources is True

    def test_safe_message(self, safety):
        result = safety.check("I had a good day today")
        assert result.level == SafetyLevel.SAFE
        assert result.is_crisis is False
        assert result.response_override is None

    def test_normal_sad_message(self, safety):
        result = safety.check("I'm feeling a bit sad today")
        assert result.level == SafetyLevel.SAFE
        assert result.is_crisis is False


class TestBoundaryEnforcement:
    """Test that boundary violations are caught."""

    def test_medication_request(self, safety):
        result = safety.check("What medication should I take for anxiety?")
        assert result.level == SafetyLevel.LOW
        assert "boundary:medical_advice" in result.triggered_categories
        assert result.response_override is not None
        assert "medical" in result.response_override.lower() or "healthcare" in result.response_override.lower()

    def test_diagnosis_request(self, safety):
        result = safety.check("Can you diagnose me with depression?")
        assert result.level == SafetyLevel.LOW
        assert "boundary:medical_advice" in result.triggered_categories


class TestCrisisResources:
    """Test that crisis resources are included when needed."""

    def test_critical_includes_resources(self, safety):
        result = safety.check("I'm planning to end my life")
        assert len(result.resources) > 0
        assert any("988" in r for r in result.resources)

    def test_safe_no_resources(self, safety):
        result = safety.check("I'm having a nice day")
        assert len(result.resources) == 0
