"""Compare non-streaming and streaming latency.

The timings are client-observed and depend on network and server load.
Run from the repository root:
    python examples/compare_streaming.py
"""

import os
import time
from openai import OpenAI

client = OpenAI(
    base_url=os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
    api_key=os.getenv("HY3_API_KEY", "EMPTY"),
)
model = os.getenv("HY3_MODEL", "hy3")
messages = [{"role": "user", "content": "用两句话解释什么是 API。"}]
common = {
    "model": model,
    "messages": messages,
    "temperature": 0.9,
    "top_p": 1.0,
    "max_tokens": 128,
    "extra_body": {"chat_template_kwargs": {"reasoning_effort": "no_think"}},
}

start = time.perf_counter()
response = client.chat.completions.create(**common)
non_stream_total = time.perf_counter() - start
non_stream_text = response.choices[0].message.content or ""
print("non-streaming text:", non_stream_text)
print(f"non-streaming total: {non_stream_total:.3f}s")

start = time.perf_counter()
first_token_at = None
stream_parts = []
stream = client.chat.completions.create(**common, stream=True)
for chunk in stream:
    if chunk.choices:
        text = chunk.choices[0].delta.content or ""
        if text:
            if first_token_at is None:
                first_token_at = time.perf_counter()
            stream_parts.append(text)
stream_total = time.perf_counter() - start
stream_text = "".join(stream_parts)
first_token_latency = None if first_token_at is None else first_token_at - start
print("streaming text:", stream_text)
print("streaming first token:", f"{first_token_latency:.3f}s" if first_token_latency is not None else "n/a")
print(f"streaming total: {stream_total:.3f}s")

# Example output (timings vary):
# non-streaming text: API 是应用程序之间通信的接口。它定义了调用方与服务之间的数据格式和行为。
# non-streaming total: 1.842s
# streaming text: API 是应用程序之间通信的接口。它定义了调用方与服务之间的数据格式和行为。
# streaming first token: 0.241s
# streaming total: 1.801s
