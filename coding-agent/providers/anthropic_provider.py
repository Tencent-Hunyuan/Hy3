"""Anthropic Provider：通过 OpenAI 兼容端点接入 Claude，无需 anthropic SDK。

Anthropic 提供了与 OpenAI 兼容的 /v1 接口，可复用同一套 chat / chat_stream
逻辑（模型名映射为 claude-*）。如需原生 anthropic SDK，可在此处扩展。
"""
from __future__ import annotations

import os

from providers.openai_provider import OpenAIProvider


class AnthropicProvider(OpenAIProvider):
    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        model: str = "claude-sonnet-4-20250514",
        reasoning_effort: str | None = None,
    ) -> None:
        base_url = base_url or "https://api.anthropic.com/v1"
        api_key = api_key or os.getenv("ANTHROPIC_API_KEY", "")
        super().__init__(base_url=base_url, api_key=api_key, model=model, reasoning_effort=reasoning_effort)
