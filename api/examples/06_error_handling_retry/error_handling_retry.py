"""Retry transient Hy3 API failures with bounded exponential backoff."""

import math
import random
import sys
import time
from collections.abc import Callable
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any

from openai import APIConnectionError, APIStatusError, APITimeoutError, RateLimitError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import create_client, model_name, print_response


def retry_delay(
    error: Exception,
    attempt: int,
    *,
    now: datetime | None = None,
) -> float:
    """Honor Retry-After, otherwise use capped exponential backoff plus jitter."""
    response = getattr(error, "response", None)
    if response is not None:
        retry_after = response.headers.get("retry-after")
        if retry_after:
            try:
                seconds = float(retry_after)
            except ValueError:
                try:
                    retry_at = parsedate_to_datetime(retry_after)
                except (TypeError, ValueError, OverflowError):
                    pass
                else:
                    if retry_at.tzinfo is None:
                        retry_at = retry_at.replace(tzinfo=timezone.utc)
                    current = now or datetime.now(timezone.utc)
                    if current.tzinfo is None:
                        current = current.replace(tzinfo=timezone.utc)
                    seconds = (retry_at - current).total_seconds()
                    return min(max(seconds, 0.0), 30.0)
            else:
                if math.isfinite(seconds):
                    return min(max(seconds, 0.0), 30.0)
    return min(2 ** (attempt - 1), 30.0) + random.uniform(0.0, 0.25)


def is_retryable(error: Exception) -> bool:
    if isinstance(error, (APIConnectionError, APITimeoutError, RateLimitError)):
        return True
    return isinstance(error, APIStatusError) and error.status_code >= 500


def call_with_retry(
    operation: Callable[[], Any],
    max_attempts: int = 5,
    sleep: Callable[[float], None] = time.sleep,
) -> Any:
    for attempt in range(1, max_attempts + 1):
        try:
            return operation()
        except (
            APIConnectionError,
            APITimeoutError,
            RateLimitError,
            APIStatusError,
        ) as exc:
            if not is_retryable(exc) or attempt == max_attempts:
                raise
            delay = retry_delay(exc, attempt)
            print(
                f"attempt {attempt}/{max_attempts} failed: {type(exc).__name__}; "
                f"retry in {delay:.2f}s"
            )
            sleep(delay)
    raise AssertionError("unreachable")


def main() -> None:
    # Disable SDK retries so this example owns the retry count and backoff policy.
    client = create_client(max_retries=0, timeout=20.0)

    def request() -> Any:
        return client.chat.completions.create(
            model=model_name(),
            messages=[{"role": "user", "content": "用一句话解释指数退避。"}],
            max_tokens=128,
        )

    response = call_with_retry(request)
    print_response(response)


if __name__ == "__main__":
    main()
