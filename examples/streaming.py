"""Streaming chat with safe per-chunk parsing.

Run from the repository root:
    python examples/streaming.py
"""

import os
from openai import OpenAI

client = OpenAI(
    base_url=os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
    api_key=os.getenv("HY3_API_KEY", "EMPTY"),
)

stream = client.chat.completions.create(
    model=os.getenv("HY3_MODEL", "hy3"),
    messages=[{"role": "user", "content": "用三点说明流式输出的好处。"}],
    temperature=0.9,
    top_p=1.0,
    max_tokens=256,
    stream=True,
    stream_options={"include_usage": True},
    extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}},
)

parts = []
finish_reason = None
usage = None
for chunk in stream:
    choice = chunk.choices[0] if chunk.choices else None
    if choice:
        text = choice.delta.content or ""
        if text:
            print(text, end="", flush=True)
            parts.append(text)
        if choice.finish_reason:
            finish_reason = choice.finish_reason
    if chunk.usage:
        usage = chunk.usage

print("\n\nfull text:", "".join(parts))
print("finish_reason:", finish_reason)
print("usage:", usage)

# Example output (chunks arrive separately; this is the reconstructed result):
# 1. 更快看到首字。
# 2. 适合实时展示。
# 3. 长回答无需等待全部生成。
# full text: 1. 更快看到首字。2. 适合实时展示。3. 长回答无需等待全部生成。
# finish_reason: stop
# usage: CompletionUsage(completion_tokens=..., prompt_tokens=..., total_tokens=...)
