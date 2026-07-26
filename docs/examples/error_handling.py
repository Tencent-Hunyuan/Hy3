"""Example 6 · Error handling & retry with exponential backoff.

Run:  python error_handling.py
"""
import os
import time
import random
from openai import OpenAI
from openai import (
    APITimeoutError, APIConnectionError, RateLimitError, InternalServerError,
)

client = OpenAI(
    base_url=os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
    api_key=os.getenv("HY3_API_KEY", "EMPTY"),
    timeout=30,
    max_retries=0,  # 关闭 SDK 内置重试，自行控制退避
)
MODEL = os.getenv("HY3_MODEL", "hy3")


def call_with_retry(messages, max_attempts=5):
    for attempt in range(1, max_attempts + 1):
        try:
            return client.chat.completions.create(
                model=MODEL, messages=messages, temperature=0.9,
                extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}},
            )
        except (APITimeoutError, APIConnectionError, InternalServerError) as e:
            wait = min(2 ** attempt, 30) + random.uniform(0, 1)
            print(f"[重试 {attempt}/{max_attempts}] {type(e).__name__}，{wait:.1f}s 后重试")
            time.sleep(wait)
        except RateLimitError as e:
            wait = min(2 ** (attempt + 1), 60) + random.uniform(0, 1)
            print(f"[限流 {attempt}/{max_attempts}] 429，{wait:.1f}s 后重试")
            time.sleep(wait)
    raise RuntimeError("超过最大重试次数，调用失败")


resp = call_with_retry([{"role": "user", "content": "你好"}])
print(resp.choices[0].message.content)
