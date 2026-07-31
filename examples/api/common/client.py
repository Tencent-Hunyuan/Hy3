"""Shared OpenAI-compatible client for Hy3 examples.

Environment variables:
  HY3_API_KEY   – TokenHub API key, or EMPTY for local servers
  HY3_BASE_URL  – default https://tokenhub.tencentmaas.com/v1
  HY3_MODEL     – default hy3
"""

from __future__ import annotations

import os
from typing import Any

from openai import OpenAI


DEFAULT_BASE_URL = "https://tokenhub.tencentmaas.com/v1"
DEFAULT_MODEL = "hy3"


def get_model() -> str:
    return os.environ.get("HY3_MODEL", DEFAULT_MODEL)


def get_client(*, timeout: float | None = 120.0, max_retries: int = 0) -> OpenAI:
    api_key = os.environ.get("HY3_API_KEY")
    if not api_key:
        raise RuntimeError(
            "Please set HY3_API_KEY (TokenHub key, or EMPTY for local vLLM/SGLang)."
        )
    base_url = os.environ.get("HY3_BASE_URL", DEFAULT_BASE_URL).rstrip("/")
    return OpenAI(
        api_key=api_key,
        base_url=base_url,
        timeout=timeout,
        max_retries=max_retries,
    )


def print_message(msg: Any, *, prefix: str = "") -> None:
    """Pretty-print an assistant message including optional reasoning / tools."""
    reasoning = getattr(msg, "reasoning_content", None)
    if reasoning:
        print(f"{prefix}reasoning_content:\n{reasoning}\n")
    if msg.content:
        print(f"{prefix}content:\n{msg.content}\n")
    tool_calls = getattr(msg, "tool_calls", None) or []
    for i, tc in enumerate(tool_calls):
        print(
            f"{prefix}tool_calls[{i}]: "
            f"id={tc.id} name={tc.function.name} args={tc.function.arguments}"
        )
