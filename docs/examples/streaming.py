"""Example 2 · Streaming (parse chunks as they arrive).

Run:  python streaming.py
"""
import os
import time
from openai import OpenAI

client = OpenAI(
    base_url=os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
    api_key=os.getenv("HY3_API_KEY", "EMPTY"),
)
MODEL = os.getenv("HY3_MODEL", "hy3")

stream = client.chat.completions.create(
    model=MODEL,
    messages=[{"role": "user", "content": "用三句话讲讲 MoE 模型。"}],
    temperature=0.9,
    stream=True,
    extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}},
)

start = time.time()
first_token_at = None
full = []
for chunk in stream:
    delta = chunk.choices[0].delta
    if delta.content:
        if first_token_at is None:
            first_token_at = time.time()
            print(f"[首 token 时延] {first_token_at - start:.2f}s")
        full.append(delta.content)
        print(delta.content, end="", flush=True)

print("\n\n[总耗时] {:.2f}s".format(time.time() - start))
print("[累计字符数] {}".format(len("".join(full))))
