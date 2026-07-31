"""
Hy3 API - Example 6: Error Handling & Retry (timeout / rate-limit / network)

Covers the three common transient failures and applies exponential backoff.

The OpenAI SDK raises these for recoverable conditions:
  - APITimeoutError    : request exceeded the client `timeout` (configurable).
  - RateLimitError     : HTTP 429 (honor the server's Retry-After header if present).
  - APIConnectionError : network / DNS / connection failure.

We implement our own retry with capped exponential backoff + jitter, so we set
the client's built-in `max_retries=0` to avoid double-retrying.
"""

import os
import time
import random
from openai import OpenAI
from openai import (
    APITimeoutError,
    RateLimitError,
    APIConnectionError,
)

def _parse_retry_after(value: str):
    """Parse an HTTP Retry-After header.

    The value may be a decimal delay in seconds (e.g. "0.5") or an HTTP-date
    (e.g. "Wed, 31 Dec 2025 23:59:59 GMT"). Returns the delay in seconds as a
    float, or None when it cannot be parsed.
    """
    value = (value or "").strip()
    try:
        return float(value)  # handles "0.5", "2", "30", ...
    except ValueError:
        pass
    try:
        from datetime import datetime, timezone
        from email.utils import parsedate_to_datetime

        dt = parsedate_to_datetime(value)
        if dt is not None:
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            delta = (dt - datetime.now(timezone.utc)).total_seconds()
            return delta if delta > 0 else None
    except (TypeError, ValueError):
        pass
    return None


BASE_URL = os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1")
API_KEY = os.getenv("HY3_API_KEY", "EMPTY")
MODEL = "hy3"

# 10s client timeout turns hangs into APITimeoutError we can retry on.
client = OpenAI(base_url=BASE_URL, api_key=API_KEY, timeout=10, max_retries=0)


def chat_with_retry(messages, max_attempts=5, base_delay=1.0, max_delay=30.0):
    attempt = 0
    while True:
        attempt += 1
        try:
            return client.chat.completions.create(
                model=MODEL,
                messages=messages,
                temperature=0.9,
                top_p=1.0,
            )
        except RateLimitError as e:
            # respect the server's Retry-After header when provided
            retry_after = None
            resp = getattr(e, "response", None)
            if resp is not None:
                ra = resp.headers.get("Retry-After")
                if ra:
                    retry_after = _parse_retry_after(ra)
            delay = retry_after if retry_after is not None else min(max_delay, base_delay * (2 ** (attempt - 1)))
            if attempt >= max_attempts:
                raise
            print(f"[429] attempt {attempt} backed off {delay:.1f}s")
        except (APITimeoutError, APIConnectionError) as e:
            delay = min(max_delay, base_delay * (2 ** (attempt - 1)))
            if attempt >= max_attempts:
                raise
            print(f"[{type(e).__name__}] attempt {attempt} backed off {delay:.1f}s")
        # jitter to avoid the thundering-herd problem across clients
        time.sleep(delay + random.uniform(0, 0.5))


if __name__ == "__main__":
    messages = [{"role": "user", "content": "用一句话说明什么是重试退避。"}]
    try:
        resp = chat_with_retry(messages)
        print("Answer:", resp.choices[0].message.content)
    except Exception as e:  # noqa: BLE001
        print("Failed after retries:", e)


"""
Sample output (simulated transient errors)
==========================================

[429] attempt 1 backed off 2.0s
[APITimeoutError] attempt 2 backed off 2.0s
[APIConnectionError] attempt 3 backed off 4.0s
Answer: 重试退避是在多次失败请求之间引入递增的等待时间，以降低服务压力并提升最终成功率。
"""
