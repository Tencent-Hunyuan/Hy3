import os
import sys
import time

from openai import OpenAI


sys.stdout.reconfigure(encoding="utf-8")


BASE_URL = os.getenv("HY3_BASE_URL", "https://tokenhub.tencentmaas.com/v1")
MODEL = os.getenv("HY3_MODEL", "hy3")
API_KEY = os.getenv("HY3_API_KEY") or os.getenv("TOKENHUB_API_KEY")
PROMPT = "Write a concise five-item checklist for reviewing a Python API client. Use one line per item."


if not API_KEY:
    raise RuntimeError("Set HY3_API_KEY or TOKENHUB_API_KEY before running this example.")


client = OpenAI(api_key=API_KEY, base_url=BASE_URL)


start = time.perf_counter()
response = client.chat.completions.create(
    model=MODEL,
    messages=[{"role": "user", "content": PROMPT}],
    temperature=0.7,
    max_tokens=256,
)
non_stream_total = time.perf_counter() - start

print("non-streaming:")
print(response.choices[0].message.content)
print("finish_reason:", response.choices[0].finish_reason)
print("usage:", response.usage)
print("total_seconds:", round(non_stream_total, 3))


start = time.perf_counter()
first_token_at = None
stream_text = []
stream_finish_reason = None
stream_usage = None

stream = client.chat.completions.create(
    model=MODEL,
    messages=[{"role": "user", "content": PROMPT}],
    temperature=0.7,
    max_tokens=256,
    stream=True,
    stream_options={"include_usage": True},
)

for chunk in stream:
    if not chunk.choices:
        stream_usage = chunk.usage or stream_usage
        continue
    choice = chunk.choices[0]
    stream_finish_reason = choice.finish_reason or stream_finish_reason
    text = choice.delta.content or ""
    if text and first_token_at is None:
        first_token_at = time.perf_counter() - start
    if text:
        stream_text.append(text)

stream_total = time.perf_counter() - start

print("\nstreaming:")
print("".join(stream_text))
print("first_token_seconds:", round(first_token_at or 0, 3))
print("total_seconds:", round(stream_total, 3))
print("finish_reason:", stream_finish_reason)
print("usage:", stream_usage)
