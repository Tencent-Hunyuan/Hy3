#!/usr/bin/env python3
"""06 – Error handling & retry with exponential backoff (timeout / 429 / network)."""

from __future__ import annotations

import json
import os
import random
import sys
import time
from pathlib import Path
from typing import Any, Callable

import httpx
from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI, RateLimitError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.client import get_client, get_model


def extract_error_payload(exc: Exception) -> dict[str, Any]:
    payload: dict[str, Any] = {"type": type(exc).__name__, "message": str(exc)}
    if isinstance(exc, APIStatusError):
        payload["status_code"] = exc.status_code
        try:
            payload["body"] = exc.response.json()
        except Exception:
            payload["body"] = exc.response.text
        retry_after = exc.response.headers.get("Retry-After")
        if retry_after:
            payload["retry_after"] = retry_after
    return payload


def should_retry(exc: Exception) -> bool:
    if isinstance(exc, (APITimeoutError, APIConnectionError, RateLimitError)):
        return True
    if isinstance(exc, APIStatusError) and exc.status_code in {408, 429, 500, 502, 503, 504}:
        return True
    if isinstance(exc, httpx.TransportError):
        return True
    return False


def backoff_seconds(attempt: int, *, retry_after: str | None = None, base: float = 0.5, cap: float = 30.0) -> float:
    if retry_after:
        try:
            return min(float(retry_after), cap)
        except ValueError:
            pass
    # Full jitter exponential backoff.
    return min(cap, base * (2**attempt)) * random.random()


def with_retries(
    fn: Callable[[], Any],
    *,
    max_attempts: int = 5,
) -> Any:
    last_exc: Exception | None = None
    for attempt in range(max_attempts):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001 – demo of broad client errors
            last_exc = exc
            info = extract_error_payload(exc)
            print(f"[attempt {attempt + 1}/{max_attempts}] error:", json.dumps(info, ensure_ascii=False))
            if attempt + 1 >= max_attempts or not should_retry(exc):
                raise
            sleep_s = backoff_seconds(attempt, retry_after=info.get("retry_after"))
            print(f"  retrying after {sleep_s:.2f}s ...")
            time.sleep(sleep_s)
    assert last_exc is not None
    raise last_exc


def demo_success_with_retry_wrapper() -> None:
    client = get_client(timeout=60.0, max_retries=0)
    model = get_model()

    def _call():
        return client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "只回复：pong"}],
            max_tokens=16,
            temperature=0.0,
        )

    print("=== Retry-wrapped happy path ===")
    resp = with_retries(_call)
    print("content:", resp.choices[0].message.content)
    print("usage:", resp.usage)


def demo_timeout_handling() -> None:
    """Illustrate timeout error shape using a very small timeout (may still succeed on warm cache)."""
    print("\n=== Timeout demonstration (1ms client timeout) ===")
    client = get_client(timeout=0.001, max_retries=0)
    model = get_model()
    try:
        with_retries(
            lambda: client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": "ping"}],
                max_tokens=8,
            ),
            max_attempts=3,
        )
    except Exception as exc:  # noqa: BLE001
        print("final failure payload:", json.dumps(extract_error_payload(exc), ensure_ascii=False, indent=2))


def demo_invalid_key_no_retry() -> None:
    print("\n=== Non-retryable 401 (invalid key) ===")
    base_url = os.environ.get("HY3_BASE_URL", "https://tokenhub.tencentmaas.com/v1").rstrip("/")
    bad = OpenAI(api_key="sk-invalid-demo-key", base_url=base_url, max_retries=0, timeout=30)
    try:
        with_retries(
            lambda: bad.chat.completions.create(
                model=get_model(),
                messages=[{"role": "user", "content": "hi"}],
                max_tokens=8,
            ),
            max_attempts=3,
        )
    except Exception as exc:  # noqa: BLE001
        info = extract_error_payload(exc)
        print("should_retry:", should_retry(exc))
        print(json.dumps(info, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    demo_success_with_retry_wrapper()
    demo_timeout_handling()
    demo_invalid_key_no_retry()
