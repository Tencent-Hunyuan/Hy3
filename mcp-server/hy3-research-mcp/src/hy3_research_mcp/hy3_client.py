"""Thin async client for the Hy3 OpenAI-compatible API.

Hy3 is served by vLLM / SGLang with an OpenAI-compatible endpoint.
Reasoning depth is controlled via chat_template_kwargs.reasoning_effort:
  - "no_think": direct response (fast)
  - "low":      light chain-of-thought
  - "high":     deep chain-of-thought (math / coding / analysis)

The client streams responses (works with vLLM / SGLang and with
streaming-only gateways such as ModelScope). The Hy3-specific
`chat_template_kwargs.reasoning_effort` body is sent by default; if the
endpoint rejects it with a 400, the client automatically retries once
without that body so it still works on generic OpenAI-compatible servers.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Literal

from openai import (
    APIConnectionError,
    APITimeoutError,
    AsyncOpenAI,
    BadRequestError,
    RateLimitError,
)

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
        temp = self._settings.hy3_temperature if temperature is None else temperature

        # Preferred body (Hy3 / vLLM / SGLang). Some gateways reject the
        # unknown field, in which case we retry without it (see _stream_once).
        body_with = {"chat_template_kwargs": {"reasoning_effort": reasoning_effort}}

        last_err: Exception | None = None
        for attempt in range(self._max_retries + 1):
            try:
                return await self._stream_once(messages, temp, body_with)
            except BadRequestError:
                # First shot on a 400 -> drop the Hy3-specific body and retry
                # once. A second 400 is a genuine bad request; surface it.
                if attempt == 0:
                    try:
                        return await self._stream_once(messages, temp, None)
                    except BadRequestError as err:
                        raise RuntimeError(
                            f"Hy3 API rejected the request: {err}"
                        ) from err
                raise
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

    async def _stream_once(
        self, messages: list[dict], temperature: float, body: dict | None
    ) -> str:
        """Open a streaming completion and concatenate the content deltas."""
        kwargs: dict = dict(
            model=self._settings.hy3_model,
            messages=messages,
            temperature=temperature,
            top_p=self._settings.hy3_top_p,
            stream=True,
        )
        if body is not None:
            kwargs["extra_body"] = body

        chunks: list[str] = []
        stream = await self._client.chat.completions.create(**kwargs)
        async for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            if delta and delta.content:
                chunks.append(delta.content)
        return "".join(chunks).strip()
