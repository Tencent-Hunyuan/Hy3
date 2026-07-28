import os
import random
import sys
import time
from email.utils import parsedate_to_datetime
from typing import Iterable

from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI, RateLimitError


sys.stdout.reconfigure(encoding="utf-8")


BASE_URL = os.getenv("HY3_BASE_URL", "https://tokenhub.tencentmaas.com/v1")
MODEL = os.getenv("HY3_MODEL", "hy3")
API_KEY = os.getenv("HY3_API_KEY") or os.getenv("TOKENHUB_API_KEY")


if not API_KEY:
    raise RuntimeError("Set HY3_API_KEY or TOKENHUB_API_KEY before running this example.")


client = OpenAI(api_key=API_KEY, base_url=BASE_URL, timeout=20.0, max_retries=0)


def backoff_delays() -> Iterable[float]:
    for base_delay in (1.0, 2.0, 4.0):
        yield base_delay + random.uniform(0.0, 0.5)


def retry_after_seconds(exc: APIStatusError) -> float | None:
    value = exc.response.headers.get("retry-after")
    if not value:
        return None
    try:
        return max(0.0, float(value))
    except ValueError:
        try:
            retry_at = parsedate_to_datetime(value)
            return max(0.0, retry_at.timestamp() - time.time())
        except (TypeError, ValueError):
            return None


def ask_with_retry(prompt: str) -> str:
    last_error: Exception | None = None

    delays = [0.0, *backoff_delays()]
    for attempt, delay in enumerate(delays, start=1):
        if delay:
            time.sleep(delay)

        try:
            response = client.chat.completions.create(
                model=MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=256,
            )
            print("attempt:", attempt)
            print("finish_reason:", response.choices[0].finish_reason)
            print("usage:", response.usage)
            return response.choices[0].message.content or ""
        except RateLimitError as exc:
            last_error = exc
            retry_after = retry_after_seconds(exc)
            if retry_after is not None and attempt < len(delays):
                delays[attempt] = retry_after
            print(f"retryable error on attempt {attempt}: {type(exc).__name__}")
        except (APITimeoutError, APIConnectionError) as exc:
            last_error = exc
            print(f"retryable error on attempt {attempt}: {type(exc).__name__}")
        except APIStatusError as exc:
            # 401/403 usually mean API key or permission problems.
            # 402 may mean billing, quota, or inactive endpoint.
            # Retry temporary server-side failures. Honor Retry-After when present.
            if exc.status_code >= 500 and attempt < len(delays):
                last_error = exc
                retry_after = retry_after_seconds(exc)
                if retry_after is not None:
                    delays[attempt] = retry_after
                print(f"retryable status on attempt {attempt}: {exc.status_code}")
                continue
            print("non-retryable status:", exc.status_code)
            print("response:", exc.response.text)
            raise

    raise RuntimeError("Hy3 request failed after retries.") from last_error


print(ask_with_retry("Give three tips for building a reliable API quickstart."))
