"""Retry transient Hy3 failures with exponential backoff and jitter."""
import os
import random
import time
from openai import APIConnectionError, APITimeoutError, APIStatusError, OpenAI

client = OpenAI(api_key=os.environ["HY3_API_KEY"], base_url="https://tokenhub.tencentmaas.com/v1", timeout=20.0, max_retries=0)
retryable_statuses = {408, 429, 500, 502, 503, 504}

for attempt in range(3):
    try:
        response = client.chat.completions.create(
            model="hy3", messages=[{"role": "user", "content": "Explain exponential backoff in one sentence."}], temperature=0.2,
        )
        print("answer:", response.choices[0].message.content)
        print("usage:", response.usage)
        break
    except APIStatusError as exc:
        if exc.status_code not in retryable_statuses or attempt == 2:
            raise
        retry_after = exc.response.headers.get("retry-after") if exc.response else None
        delay = float(retry_after) if retry_after else min(30.0, 2 ** attempt + random.random())
        print(f"HTTP {exc.status_code}; retrying in {delay:.2f}s")
        time.sleep(delay)
    except (APITimeoutError, APIConnectionError) as exc:
        if attempt == 2:
            raise
        delay = min(30.0, 2 ** attempt + random.random())
        print(f"{type(exc).__name__}; retrying in {delay:.2f}s")
        time.sleep(delay)

# Example output:
# HTTP 429; retrying in 1.37s
# answer: Exponential backoff increases the wait after consecutive failures.
