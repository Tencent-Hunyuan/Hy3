"""Bounded retries for timeouts, network failures, 429, and transient 5xx.

Run from the repository root:
    python examples/error_retry.py
"""

import os
import random
import time

import openai
from openai import OpenAI

client = OpenAI(
    base_url=os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
    api_key=os.getenv("HY3_API_KEY", "EMPTY"),
    timeout=30.0,
    max_retries=0,  # Keep retry policy explicit in this example.
)


def ask_with_retry(messages, attempts=4):
    for attempt in range(attempts):
        try:
            return client.chat.completions.create(
                model=os.getenv("HY3_MODEL", "hy3"),
                messages=messages,
                temperature=0.9,
                top_p=1.0,
                max_tokens=128,
                extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}},
            )
        except openai.RateLimitError as exc:
            retry_after = exc.response.headers.get("retry-after") if exc.response else None
            delay = float(retry_after) if retry_after else min(8.0, 0.5 * (2 ** attempt))
            reason = "429 rate limit"
        except (openai.APITimeoutError, openai.APIConnectionError) as exc:
            delay = min(8.0, 0.5 * (2 ** attempt))
            reason = type(exc).__name__
        except openai.APIStatusError as exc:
            if exc.status_code < 500:
                raise  # 4xx errors such as 400/401 are not fixed by retrying.
            delay = min(8.0, 0.5 * (2 ** attempt))
            reason = f"HTTP {exc.status_code}"

        if attempt == attempts - 1:
            raise RuntimeError(f"request failed after {attempts} attempts: {reason}") from exc
        delay += random.uniform(0.0, 0.25)
        print(f"{reason}; retrying in {delay:.2f}s")
        time.sleep(delay)


response = ask_with_retry([{"role": "user", "content": "输出 OK。"}])
print("answer:", response.choices[0].message.content)
print("request_id:", response.id)

# Example output when the first request is rate-limited:
# 429 rate limit; retrying in 1.17s
# answer: OK
# request_id: chatcmpl-...
