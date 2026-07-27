"""Retry transient Hy3 API failures with bounded exponential backoff.

Run from the repository root:
    python examples/api/06_error_handling.py
"""

from __future__ import annotations

import random
import time
from collections.abc import Callable
from typing import Any, TypeVar

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    InternalServerError,
    RateLimitError,
)

from common import (
    Hy3Config,
    completion_summary,
    create_client,
    print_json,
    reasoning_extra_body,
)

ResultT = TypeVar("ResultT")


def is_retryable(error: Exception) -> bool:
    if isinstance(
        error,
        (APITimeoutError, APIConnectionError, RateLimitError, InternalServerError),
    ):
        return True
    return isinstance(error, APIStatusError) and error.status_code >= 500


def retry_after_seconds(error: Exception) -> float | None:
    response = getattr(error, "response", None)
    headers = getattr(response, "headers", None)
    if not headers:
        return None
    raw_value = headers.get("retry-after")
    if raw_value is None:
        return None
    try:
        seconds = float(raw_value)
    except (TypeError, ValueError):
        return None
    return max(0.0, seconds)


def call_with_retry(
    operation: Callable[[], ResultT],
    *,
    max_attempts: int = 5,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    sleep: Callable[[float], None] = time.sleep,
    random_unit: Callable[[], float] = random.random,
) -> ResultT:
    """Retry timeouts, connection errors, 429s, and 5xx responses only."""
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")

    for attempt in range(1, max_attempts + 1):
        try:
            return operation()
        except Exception as error:
            if not is_retryable(error) or attempt == max_attempts:
                raise
            server_delay = retry_after_seconds(error)
            exponential = min(max_delay, base_delay * (2 ** (attempt - 1)))
            delay = server_delay if server_delay is not None else exponential
            delay = min(max_delay, delay + random_unit())
            print(
                f"Attempt {attempt}/{max_attempts} failed with "
                f"{type(error).__name__}; retrying in {delay:.2f}s."
            )
            sleep(delay)

    raise AssertionError("The retry loop must return or raise")


def main() -> None:
    config = Hy3Config.from_env()
    # Disable the SDK's built-in retries so this example owns the retry policy.
    client = create_client(config, max_retries=0)
    request: dict[str, Any] = {
        "model": config.model,
        "messages": [{"role": "user", "content": "请用一句话解释指数退避。"}],
        "temperature": 0.9,
        "top_p": 1.0,
        "max_tokens": 256,
        "extra_body": reasoning_extra_body(config, enabled=False),
    }
    print_json("Request", request)
    completion = call_with_retry(
        lambda: client.chat.completions.create(**request),
        max_attempts=5,
    )
    print_json("Response", completion_summary(completion))


if __name__ == "__main__":
    main()
