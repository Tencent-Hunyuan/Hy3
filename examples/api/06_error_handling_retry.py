"""Retry Hy3 requests on transient failures with exponential backoff."""

from __future__ import annotations

import email.utils
import random
import time
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any

import openai
from _client import get_client, model_name, print_completion_metadata

MAX_ATTEMPTS = 5
RETRYABLE_STATUS_CODES = {408, 409, 429, 500, 502, 503, 504}


def retry_after_seconds(exc: openai.APIStatusError) -> float | None:
    value = exc.response.headers.get("retry-after")
    if not value:
        return None
    try:
        return max(0.0, float(value))
    except ValueError:
        try:
            retry_at = email.utils.parsedate_to_datetime(value)
            if retry_at.tzinfo is None:
                retry_at = retry_at.replace(tzinfo=timezone.utc)
            return max(0.0, (retry_at - datetime.now(timezone.utc)).total_seconds())
        except (TypeError, ValueError):
            return None


def should_retry(exc: Exception) -> bool:
    if isinstance(exc, (openai.APIConnectionError, openai.APITimeoutError)):
        return True
    if isinstance(exc, openai.APIStatusError):
        return exc.status_code in RETRYABLE_STATUS_CODES
    return False


def backoff_seconds(attempt: int, exc: Exception) -> float:
    if isinstance(exc, openai.APIStatusError):
        server_delay = retry_after_seconds(exc)
        if server_delay is not None:
            return min(server_delay, 60.0)
    exponential = min(2 ** (attempt - 1), 30)
    return exponential + random.uniform(0, exponential * 0.25)


def with_retry(operation: Callable[[], Any]) -> Any:
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            return operation()
        except Exception as exc:
            if not should_retry(exc) or attempt == MAX_ATTEMPTS:
                raise
            delay = backoff_seconds(attempt, exc)
            request_id = getattr(exc, "request_id", None)
            print(
                f"attempt {attempt} failed: {type(exc).__name__}; "
                f"request_id={request_id}; retrying in {delay:.2f}s"
            )
            time.sleep(delay)
    raise RuntimeError("unreachable")


def main() -> None:
    # Disable the SDK's built-in retries so this example has one retry layer.
    client = get_client(max_retries=0, timeout=30.0)

    def request() -> Any:
        return client.chat.completions.create(
            model=model_name(),
            messages=[{"role": "user", "content": "回复：重试示例成功"}],
            temperature=0.9,
            top_p=1.0,
            max_tokens=128,
        )

    try:
        response = with_retry(request)
    except openai.AuthenticationError as exc:
        raise SystemExit("Authentication failed: check HY3_API_KEY.") from exc
    except openai.BadRequestError as exc:
        raise SystemExit(f"Bad request (not retried): {exc}") from exc

    print(response.choices[0].message.content)
    print_completion_metadata(response)


if __name__ == "__main__":
    main()
