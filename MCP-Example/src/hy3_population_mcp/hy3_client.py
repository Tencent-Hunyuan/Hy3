"""Async OpenAI-compatible client for Hy3."""

from __future__ import annotations

import json
import logging
from collections.abc import Sequence
from typing import Any

from openai import AsyncOpenAI

from .exceptions import Hy3RequestError
from .settings import Hy3Settings

logger = logging.getLogger(__name__)


class Hy3Client:
    """Small, testable wrapper around the Hy3 chat completions endpoint."""

    def __init__(
        self,
        settings: Hy3Settings | None = None,
        *,
        client: Any | None = None,
    ) -> None:
        self.settings = settings or Hy3Settings()
        self._client = client

    @property
    def client(self) -> AsyncOpenAI | Any:
        if self._client is None:
            self._client = AsyncOpenAI(
                api_key=self.settings.require_api_key(),
                base_url=self.settings.base_url,
                timeout=self.settings.timeout_seconds,
                max_retries=self.settings.max_retries,
            )
        return self._client

    async def complete(
        self,
        messages: Sequence[dict[str, str]],
        *,
        reasoning_effort: str | None = None,
    ) -> str:
        """Call Hy3 and return the assistant text, with safe domain errors."""

        self.settings.require_api_key()
        effort = reasoning_effort or self.settings.reasoning_effort
        try:
            response = await self.client.chat.completions.create(
                model=self.settings.model,
                messages=list(messages),
                temperature=0.2,
                extra_body={"chat_template_kwargs": {"reasoning_effort": effort}},
            )
        except Exception as exc:
            logger.exception("Hy3 API request failed")
            raise Hy3RequestError(f"Hy3 API request failed: {type(exc).__name__}.") from exc

        try:
            content = response.choices[0].message.content
        except (AttributeError, IndexError, TypeError) as exc:
            raise Hy3RequestError("Hy3 returned no assistant message.") from exc
        if not isinstance(content, str) or not content.strip():
            raise Hy3RequestError("Hy3 returned an empty assistant message.")
        return content.strip()

    async def complete_json(
        self,
        messages: Sequence[dict[str, str]],
        *,
        reasoning_effort: str | None = None,
    ) -> dict[str, Any]:
        """Request structured JSON, tolerating a fenced JSON response."""

        content = await self.complete(messages, reasoning_effort=reasoning_effort)
        candidate = content.strip()
        fence = chr(96) * 3
        if candidate.startswith(fence):
            candidate = candidate.strip(chr(96))
            if candidate.startswith("json"):
                candidate = candidate[4:].lstrip()
        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError:
            return {
                "summary": content,
                "key_findings": [],
                "caveats": ["Hy3 response was not valid JSON; raw text is preserved."],
            }
        if not isinstance(parsed, dict):
            return {
                "summary": content,
                "key_findings": [],
                "caveats": ["Hy3 response JSON was not an object; raw text is preserved."],
            }
        return parsed
