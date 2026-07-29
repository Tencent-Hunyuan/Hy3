"""Shared configuration and utilities for the Hy3 API examples."""

from __future__ import annotations

import os
import random
import time
from dataclasses import dataclass
from typing import Any, Callable, TypeVar


SUPPORTED_PROVIDERS = frozenset({"tokenhub", "token_plan", "self_hosted"})
SUPPORTED_REASONING_EFFORTS = frozenset({"no_think", "low", "high"})
T = TypeVar("T")


@dataclass(frozen=True)
class Hy3Settings:
    """Connection settings shared by all examples."""

    provider: str
    base_url: str
    api_key: str
    model: str
    timeout: float

    @classmethod
    def from_env(cls) -> "Hy3Settings":
        provider = os.getenv("HY3_PROVIDER", "self_hosted").strip().lower()
        if provider not in SUPPORTED_PROVIDERS:
            choices = ", ".join(sorted(SUPPORTED_PROVIDERS))
            raise ValueError(f"HY3_PROVIDER must be one of: {choices}")

        default_base_url = {
            "tokenhub": "https://tokenhub.tencentmaas.com/v1",
            "token_plan": "https://api.lkeap.cloud.tencent.com/plan/v3",
            "self_hosted": "http://127.0.0.1:8000/v1",
        }[provider]
        base_url = os.getenv("HY3_BASE_URL", default_base_url).strip().rstrip("/")
        api_key = os.getenv(
            "HY3_API_KEY",
            "EMPTY" if provider == "self_hosted" else "",
        ).strip()
        if provider != "self_hosted" and not api_key:
            raise ValueError(
                "HY3_API_KEY is required for tokenhub and token_plan providers"
            )

        model = os.getenv("HY3_MODEL", "hy3").strip()
        try:
            timeout = float(os.getenv("HY3_TIMEOUT", "60"))
        except ValueError as exc:
            raise ValueError("HY3_TIMEOUT must be a positive number") from exc
        if timeout <= 0:
            raise ValueError("HY3_TIMEOUT must be a positive number")

        return cls(
            provider=provider,
            base_url=base_url,
            api_key=api_key,
            model=model,
            timeout=timeout,
        )


def create_client(settings: Hy3Settings) -> Any:
    """Create an OpenAI-compatible client without importing the SDK in tests."""

    from openai import OpenAI

    return OpenAI(
        api_key=settings.api_key,
        base_url=settings.base_url,
        timeout=settings.timeout,
    )


def usage_to_dict(usage: Any) -> dict[str, int] | None:
    """Normalize OpenAI usage objects for readable output."""

    if usage is None:
        return None
    if hasattr(usage, "model_dump"):
        return usage.model_dump()
    return {
        key: getattr(usage, key)
        for key in ("prompt_tokens", "completion_tokens", "total_tokens")
        if hasattr(usage, key)
    }


def reasoning_extra_body(effort: str, provider: str) -> dict[str, Any]:
    """Return the provider-specific request body for Hy3 reasoning modes."""

    normalized_effort = effort.strip().lower()
    if normalized_effort not in SUPPORTED_REASONING_EFFORTS:
        choices = ", ".join(sorted(SUPPORTED_REASONING_EFFORTS))
        raise ValueError(f"reasoning effort must be one of: {choices}")

    normalized_provider = provider.strip().lower()
    if normalized_provider not in SUPPORTED_PROVIDERS:
        choices = ", ".join(sorted(SUPPORTED_PROVIDERS))
        raise ValueError(f"provider must be one of: {choices}")

    if normalized_provider == "self_hosted":
        return {
            "chat_template_kwargs": {
                "reasoning_effort": normalized_effort,
            }
        }
    return {"reasoning_effort": normalized_effort}


def _status_code_from_error(error: BaseException) -> int | None:
    status_code = getattr(error, "status_code", None)
    if isinstance(status_code, int):
        return status_code
    response = getattr(error, "response", None)
    response_status = getattr(response, "status_code", None)
    return response_status if isinstance(response_status, int) else None


def is_retryable_error(error: BaseException) -> bool:
    """Return whether an API failure is safe to retry."""

    status_code = _status_code_from_error(error)
    if status_code is not None:
        return status_code in {408, 429} or 500 <= status_code <= 599

    if isinstance(error, (ConnectionError, TimeoutError)):
        return True
    error_name = type(error).__name__.lower()
    return "connection" in error_name or "timeout" in error_name


def call_with_retry(
    operation: Callable[[], T],
    *,
    max_attempts: int = 4,
    base_delay: float = 1.0,
    max_delay: float = 8.0,
    sleep_fn: Callable[[float], None] = time.sleep,
    random_fn: Callable[[], float] = random.random,
    on_retry: Callable[[int, float, BaseException], None] | None = None,
) -> T:
    """Run an operation with bounded exponential backoff and jitter."""

    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")
    if base_delay < 0:
        raise ValueError("base_delay must not be negative")
    if max_delay < 0:
        raise ValueError("max_delay must not be negative")

    for attempt in range(1, max_attempts + 1):
        try:
            return operation()
        except Exception as error:
            if not is_retryable_error(error) or attempt == max_attempts:
                raise
            delay = min(base_delay * (2 ** (attempt - 1)) + random_fn(), max_delay)
            if on_retry is not None:
                on_retry(attempt, delay, error)
            sleep_fn(delay)

    raise RuntimeError("unreachable retry state")
