"""Thin async client for the Hy3 OpenAI-compatible API.

Hy3 is served by vLLM / SGLang with an OpenAI-compatible endpoint.
Reasoning depth is controlled via chat_template_kwargs.reasoning_effort:
  - "no_think": direct response (fast)
  - "low":      light chain-of-thought
  - "high":     deep chain-of-thought (math / coding / analysis)
"""

from __future__ import annotations

import asyncio
import logging
from typing import Literal

from openai import APIConnectionError, APITimeoutError, AsyncOpenAI, RateLimitError

from .config import Settings

logger = logging.getLogger(__name__)

ReasoningEffort = Literal["no_think", "low", "high"]

_RETRYABLE = (APIConnectionError, APITimeoutError, RateLimitError)


class Hy3Client:
    """Async wrapper around the Hy3 chat completions endpoint with retry."""

    def __init__(self, settings: Settings, max_retries: int = 2) -> None:
        self._settings = settings
        self._max_retries = max_retries
        self._client = AsyncOpenAI(
            base_url=settings.hy3_base_url,
            api_key=settings.hy3_api_key,
            timeout=settings.hy3_timeout,
            max_retries=0,
        )

    async def chat(
        self,
        system: str,
        user: str,
        reasoning_effort: ReasoningEffort = "no_think",
        temperature: float | None = None,
    ) -> str:
        """Send a single-turn chat request to Hy3 and return the text answer."""
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": user})

        last_err: Exception | None = None
        for attempt in range(self._max_retries + 1):
            try:
                response = await self._client.chat.completions.create(
                    model=self._settings.hy3_model,
                    messages=messages,
                    temperature=(
                        self._settings.hy3_temperature
                        if temperature is None
                        else temperature
                    ),
                    top_p=self._settings.hy3_top_p,
                    extra_body={
                        "chat_template_kwargs": {"reasoning_effort": reasoning_effort}
                    },
                )
                content = response.choices[0].message.content or ""
                return content.strip()
            except _RETRYABLE as err:
                last_err = err
                wait = 2.0 * (attempt + 1)
                logger.warning(
                    "Hy3 request failed (attempt %d/%d): %s; retrying in %.0fs",
                    attempt + 1,
                    self._max_retries + 1,
                    err,
                    wait,
                )
                if attempt < self._max_retries:
                    await asyncio.sleep(wait)

        raise RuntimeError(
            f"Hy3 API unreachable after {self._max_retries + 1} attempts: {last_err}. "
            f"Check HY3_BASE_URL ({self._settings.hy3_base_url}) and that the "
            "vLLM/SGLang server is running."
        )
