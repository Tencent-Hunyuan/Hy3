"""Example 3 · Latency: non-streaming vs streaming (TTFT & E2E).

Run:  python latency_compare.py
"""
import os
import time
from openai import OpenAI

client = OpenAI(
    base_url=os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
    api_key=os.getenv("HY3_API_KEY", "EMPTY"),
)
MODEL = os.getenv("HY3_MODEL", "hy3")
PROMPT = "请写一段 200 字左右的混元大模型介绍。"

# 非流式
t0 = time.time()
client.chat.completions.create(
    model=MODEL, messages=[{"role": "user", "content": PROMPT}],
    temperature=0.9, stream=False,
    extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}},
)
non_stream_total = time.time() - t0

# 流式：测首 token 与总耗时（完整消费流，不提前中断）
t1 = time.time()
first = None
for chunk in client.chat.completions.create(
    model=MODEL, messages=[{"role": "user", "content": PROMPT}],
    temperature=0.9, stream=True,
    extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}},
):
    if chunk.choices[0].delta.content:
        if first is None:
            first = time.time() - t1
stream_total = time.time() - t1

print(f"非流式 总耗时: {non_stream_total:.2f}s (无首 token 概念)")
print(f"流式   首token: {first:.2f}s, 总耗时: {stream_total:.2f}s")
