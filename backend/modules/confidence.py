"""
Response Confidence Scoring Module
====================================

Scores the confidence/quality of an AI response based on
multiple heuristic factors:

  1. Emotion clarity   → Was the emotion clearly detected?
  2. Memory relevance  → Did we find relevant past context?
  3. Response quality   → Length, structure, empathy markers
  4. Safety alignment   → No safety flags in the response itself
  5. Strategy alignment → Does response align with selected strategy?

Confidence score is 0.0 - 1.0, displayed to the user as a quality indicator.
This is NOT a measure of factual accuracy — it's a measure of
how well the system understood the user and crafted an appropriate response.
"""

import re
from dataclasses import dataclass


@dataclass
class ConfidenceScore:
    """Breakdown of confidence scoring factors."""
    overall: float           # 0.0 - 1.0
    emotion_clarity: float   # How clear the emotion signal was
    memory_relevance: float  # Quality of retrieved memory context
    response_quality: float  # Structural quality of the response
    strategy_alignment: float  # Alignment with therapy strategy

    def to_dict(self) -> dict:
        return {
            "overall": round(self.overall, 2),
            "emotion_clarity": round(self.emotion_clarity, 2),
            "memory_relevance": round(self.memory_relevance, 2),
            "response_quality": round(self.response_quality, 2),
            "strategy_alignment": round(self.strategy_alignment, 2),
        }


# ── Empathy markers ─────────────────────────────────────────────────
# Phrases that indicate an empathetic, therapeutically-aligned response.

EMPATHY_MARKERS = [
    r"\bi\s+hear\s+you\b",
    r"\bthat\s+(?:sounds|must\s+be|seems)\b",
    r"\bit'?s\s+(?:okay|understandable|normal|valid)\b",
    r"\byou'?re\s+not\s+alone\b",
    r"\bi\s+(?:understand|appreciate)\b",
    r"\bthank\s+you\s+for\s+sharing\b",
    r"\byour\s+feelings\s+(?:are|matter)\b",
]

# ── Strategy-specific markers ───────────────────────────────────────

STRATEGY_MARKERS = {
    "cbt": [
        r"\bthought(?:s)?\b",
        r"\bbelief(?:s)?\b",
        r"\breframe\b",
        r"\bchallenge\b",
        r"\bevidence\b",
        r"\bpattern(?:s)?\b",
        r"\bcognitive\b",
    ],
    "dbt": [
        r"\bmindful(?:ness)?\b",
        r"\bground(?:ing|ed)?\b",
        r"\bbreathe?\b",
        r"\btolera(?:nce|te)\b",
        r"\baccept(?:ance)?\b",
        r"\bregulat(?:e|ion)\b",
        r"\bwise\s+mind\b",
    ],
    "supportive": [
        r"\blisten\b",
        r"\bhere\s+for\s+you\b",
        r"\bsafe\s+space\b",
        r"\bvalid(?:ate|ation)?\b",
        r"\bsupport\b",
        r"\bshare\b",
    ],
}


class ConfidenceScorer:
    """Scores the quality/confidence of a generated response."""

    def __init__(self):
        self._empathy_patterns = [
            re.compile(p, re.IGNORECASE) for p in EMPATHY_MARKERS
        ]
        self._strategy_patterns = {}
        for strategy, patterns in STRATEGY_MARKERS.items():
            self._strategy_patterns[strategy] = [
                re.compile(p, re.IGNORECASE) for p in patterns
            ]

    def score(
        self,
        response_text: str,
        emotion: str,
        emotion_intensity: int,
        strategy: str,
        memory_results_count: int,
        had_long_term_matches: bool,
    ) -> ConfidenceScore:
        """
        Score the confidence of a response.

        Args:
            response_text: The AI-generated response text.
            emotion: Detected user emotion.
            emotion_intensity: Emotion intensity (1-10).
            strategy: Selected therapy strategy name.
            memory_results_count: Number of short-term memory entries.
            had_long_term_matches: Whether long-term memory found matches.

        Returns:
            ConfidenceScore with overall and per-factor scores.
        """
        # 1. Emotion clarity: higher intensity = clearer signal
        if emotion == "neutral":
            emotion_clarity = 0.4  # Neutral is ambiguous
        else:
            emotion_clarity = min(1.0, 0.3 + (emotion_intensity / 10) * 0.7)

        # 2. Memory relevance: more context = better response
        memory_score = 0.5  # Base score
        if memory_results_count > 3:
            memory_score += 0.2
        if memory_results_count > 8:
            memory_score += 0.1
        if had_long_term_matches:
            memory_score += 0.2
        memory_relevance = min(1.0, memory_score)

        # 3. Response quality: length, empathy markers, structure
        response_quality = self._score_response_quality(response_text)

        # 4. Strategy alignment: does response match selected strategy?
        strategy_alignment = self._score_strategy_alignment(
            response_text, strategy
        )

        # Overall: weighted average
        overall = (
            emotion_clarity * 0.2
            + memory_relevance * 0.2
            + response_quality * 0.35
            + strategy_alignment * 0.25
        )

        return ConfidenceScore(
            overall=overall,
            emotion_clarity=emotion_clarity,
            memory_relevance=memory_relevance,
            response_quality=response_quality,
            strategy_alignment=strategy_alignment,
        )

    def _score_response_quality(self, text: str) -> float:
        """Score the structural quality of the response."""
        score = 0.3  # Base

        # Length: too short or too long is penalized
        word_count = len(text.split())
        if 30 <= word_count <= 200:
            score += 0.2  # Good length
        elif 20 <= word_count <= 300:
            score += 0.1  # Acceptable
        # else: too short or too long → no bonus

        # Empathy markers
        empathy_count = sum(
            1 for p in self._empathy_patterns if p.search(text)
        )
        score += min(0.3, empathy_count * 0.1)

        # Has a question (engaging the user)
        if "?" in text:
            score += 0.1

        # Has paragraphs (structured response)
        if "\n" in text:
            score += 0.1

        return min(1.0, score)

    def _score_strategy_alignment(self, text: str, strategy: str) -> float:
        """Score how well the response aligns with the selected strategy."""
        patterns = self._strategy_patterns.get(strategy, [])
        if not patterns:
            return 0.5  # Unknown strategy → neutral score

        match_count = sum(1 for p in patterns if p.search(text))
        # At least 1 match → decent alignment; 3+ → strong
        if match_count >= 3:
            return 0.95
        elif match_count >= 2:
            return 0.8
        elif match_count >= 1:
            return 0.65
        return 0.4


# ── Module-level singleton ──────────────────────────────────────────
confidence_scorer = ConfidenceScorer()
