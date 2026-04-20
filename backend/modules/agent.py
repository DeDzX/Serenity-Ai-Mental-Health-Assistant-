"""
LLM Agent Module
=================

Handles communication with the LLM provider (OpenRouter) to generate
therapeutic responses. This module:

  1. Assembles the full prompt (system + user message)
  2. Calls the OpenRouter API (OpenAI-compatible)
  3. Handles errors and retries
  4. Supports model fallback

The agent does NOT handle safety, emotion detection, or memory —
those are handled by other modules in the pipeline.
"""

import httpx
from typing import Optional

from backend.config import Config
from backend.prompts.system_prompt import build_system_prompt


class Agent:
    """
    LLM agent that generates therapeutic responses via OpenRouter.

    Usage:
        agent = Agent()
        response = await agent.generate(
            user_message="I'm feeling anxious",
            system_prompt=built_prompt,
        )
    """

    def __init__(self):
        self.api_key = Config.OPENROUTER_API_KEY
        self.base_url = Config.OPENROUTER_BASE_URL
        self.model = Config.LLM_MODEL
        self.temperature = Config.LLM_TEMPERATURE
        self.max_tokens = Config.LLM_MAX_TOKENS

        # Fallback models in case primary fails
        self._fallback_models = [
            "openai/gpt-4o-mini",
            "meta-llama/llama-3.1-8b-instruct:free",
        ]

    async def generate(
        self,
        user_message: str,
        strategy: str = "supportive",
        user_profile: str = "",
        short_term_memory: str = "",
        long_term_memory: str = "",
        emotion: str = "neutral",
        intensity: int = 1,
        emotion_trend: str = "",
    ) -> str:
        """
        Generate a therapeutic response.

        Args:
            user_message: The user's current message.
            strategy: Selected therapy strategy.
            user_profile: Formatted user profile context.
            short_term_memory: Formatted conversation history.
            long_term_memory: Formatted relevant past memories.
            emotion: Detected emotion label.
            intensity: Emotion intensity (1-10).
            emotion_trend: Emotional trend description.

        Returns:
            Generated response text.
        """
        # Build the complete system prompt with all context
        system_prompt = build_system_prompt(
            strategy=strategy,
            user_profile=user_profile,
            short_term_memory=short_term_memory,
            long_term_memory=long_term_memory,
            emotion=emotion,
            intensity=intensity,
            emotion_trend=emotion_trend,
        )

        # Try primary model, then fallbacks
        models_to_try = [self.model] + [
            m for m in self._fallback_models if m != self.model
        ]

        last_error = None
        for model in models_to_try:
            try:
                response = await self._call_api(system_prompt, user_message, model)
                return response
            except Exception as e:
                last_error = e
                print(f"[WARNING] Model {model} failed: {e}")
                continue

        # All models failed — return a graceful fallback
        print(f"[ERROR] All models failed. Last error: {last_error}")
        return self._offline_fallback(emotion)

    async def _call_api(
        self,
        system_prompt: str,
        user_message: str,
        model: str,
    ) -> str:
        """
        Make an API call to OpenRouter.

        Args:
            system_prompt: The full system prompt.
            user_message: The user's message.
            model: Model identifier to use.

        Returns:
            Generated text response.

        Raises:
            Exception on API errors.
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://mental-health-ai-assistant.local",
            "X-Title": "Adaptive Mental Health AI Assistant",
        }

        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "top_p": 0.9,
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
            )

            if response.status_code != 200:
                error_body = response.text
                raise Exception(
                    f"API returned {response.status_code}: {error_body}"
                )

            data = response.json()

            # Extract the response text
            choices = data.get("choices", [])
            if not choices:
                raise Exception("No choices in API response")

            return choices[0]["message"]["content"].strip()

    @staticmethod
    def _offline_fallback(emotion: str) -> str:
        """
        Fallback response when all LLM providers fail.
        This ensures the user always gets a helpful, safe response.
        """
        fallbacks = {
            "sadness": (
                "I can see you're going through a difficult time. While I'm "
                "experiencing a technical issue right now, I want you to know "
                "that your feelings are valid. Please consider reaching out to "
                "a trusted friend, family member, or professional counselor. "
                "You don't have to face this alone. 💙"
            ),
            "anxiety": (
                "I notice you may be feeling anxious. While I'm having a technical "
                "difficulty, here's something that might help right now: Try taking "
                "a slow, deep breath — in for 4 seconds, hold for 4, out for 4. "
                "Repeat a few times. If anxiety persists, please consider speaking "
                "with a mental health professional. 💙"
            ),
            "anger": (
                "It sounds like you're feeling frustrated or angry. While I'm "
                "experiencing a technical issue, please take a moment to breathe. "
                "Your feelings are valid. If you'd like to talk to someone, "
                "consider reaching out to a counselor or trusted person. 💙"
            ),
        }

        return fallbacks.get(
            emotion,
            "Thank you for reaching out. I'm experiencing a brief technical "
            "issue, but I want you to know that I care about your wellbeing. "
            "If you need immediate support, please reach out to a crisis "
            "helpline (988) or a mental health professional. I'll be back soon. 💙"
        )


# ── Module-level singleton ──────────────────────────────────────────
agent = Agent()
