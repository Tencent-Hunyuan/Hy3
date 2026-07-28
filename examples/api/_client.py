"""Shared client configuration for the standalone Hy3 API examples."""

from __future__ import annotations

import os
from typing import Any

from openai import OpenAI

DEFAULT_BASE_URL = "https://tokenhub.tencentmaas.com/v1"
DEFAULT_MODEL = "hy3"


def get_client(*, max_retries: int = 2, timeout: float = 120.0) -> OpenAI:
    """Create an OpenAI-compatible client from environment variables."""
    api_key = os.getenv("HY3_API_KEY")
    if not api_key:
        raise SystemExit(
            "HY3_API_KEY is not set. See quickstart.md or examples/api/.env.example."
        )
    return OpenAI(
        api_key=api_key,
        base_url=os.getenv("HY3_BASE_URL", DEFAULT_BASE_URL),
        max_retries=max_retries,
        timeout=timeout,
    )


def model_name() -> str:
    return os.getenv("HY3_MODEL", DEFAULT_MODEL)


def is_tokenhub() -> bool:
    return "tokenhub.tencentmaas.com" in os.getenv("HY3_BASE_URL", DEFAULT_BASE_URL)


def reasoning_options(enabled: bool, effort: str = "high") -> dict[str, Any]:
    """Return provider-specific fields for Hy3 reasoning mode.

    TokenHub exposes top-level ``thinking`` and ``reasoning_effort`` fields.
    The self-hosted vLLM/SGLang recipe passes ``reasoning_effort`` through the
    chat template.
    """
    if is_tokenhub():
        options: dict[str, Any] = {
            "thinking": {"type": "enabled" if enabled else "disabled"}
        }
        if enabled:
            options["reasoning_effort"] = effort
        return options
    return {
        "chat_template_kwargs": {"reasoning_effort": effort if enabled else "no_think"}
    }


def extra_field(obj: Any, name: str) -> Any:
    """Read an optional SDK field without depending on a specific SDK version."""
    value = getattr(obj, name, None)
    if value is not None:
        return value
    model_extra = getattr(obj, "model_extra", None) or {}
    return model_extra.get(name)


def print_completion_metadata(response: Any) -> None:
    """Print the common fields developers should inspect in a response."""
    choice = response.choices[0]
    usage = response.usage
    print("\n--- response metadata ---")
    print(f"id: {response.id}")
    print(f"model: {response.model}")
    print(f"finish_reason: {choice.finish_reason}")
    if usage:
        print(
            "usage: "
            f"prompt={usage.prompt_tokens}, "
            f"completion={usage.completion_tokens}, "
            f"total={usage.total_tokens}"
        )
