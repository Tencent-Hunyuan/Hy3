"""OpenAI-compatible client wrapper for Hy3 API."""

from __future__ import annotations

import os
import sys
from typing import Literal

from openai import OpenAI

ReasoningEffort = Literal["no_think", "low", "high"]

DEFAULT_BASE_URL = "http://127.0.0.1:8000/v1"
DEFAULT_API_KEY = "EMPTY"
DEFAULT_MODEL = "hy3"


def _warn_insecure_endpoint(base_url: str) -> None:
    if base_url.startswith("http://") and "127.0.0.1" not in base_url and "localhost" not in base_url:
        print(
            f"[hy3-research-assistant] Warning: using plaintext HTTP to {base_url}",
            file=sys.stderr,
        )


class Hy3Client:
    """Thin wrapper around the OpenAI SDK for Hy3 chat completions."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
    ) -> None:
        self.base_url = base_url or os.environ.get("HY3_BASE_URL", DEFAULT_BASE_URL)
        self.api_key = api_key or os.environ.get("HY3_API_KEY", DEFAULT_API_KEY)
        self.model = model or os.environ.get("HY3_MODEL", DEFAULT_MODEL)
        _warn_insecure_endpoint(self.base_url)
        self._client = OpenAI(base_url=self.base_url, api_key=self.api_key)

    def chat(
        self,
        system_prompt: str,
        user_prompt: str,
        reasoning_effort: ReasoningEffort = "high",
        temperature: float = 0.7,
    ) -> str:
        response = self._client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            extra_body={"chat_template_kwargs": {"reasoning_effort": reasoning_effort}},
        )
        content = response.choices[0].message.content
        return content or ""
