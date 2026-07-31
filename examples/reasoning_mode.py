"""
Hy3 API - Example 5: Reasoning Mode (thinking ON vs OFF)

Thinking is controlled by `reasoning_effort`, passed via `chat_template_kwargs`
(Python SDK: extra_body). Values:
  - "no_think" : fast thinking, direct answer
  - "low"      : light thinking
  - "high"     : deep chain-of-thought (slow thinking)
The effective default depends on the chat template used at deployment (the
README Quickstart example uses `no_think`); always set `reasoning_effort`
explicitly for deterministic behavior. When thinking is enabled, the
chain-of-thought is returned in `reasoning_content` (separate from `content`).
"""

import os
from openai import OpenAI

BASE_URL = os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1")
API_KEY = os.getenv("HY3_API_KEY", "EMPTY")
MODEL = "hy3"

client = OpenAI(base_url=BASE_URL, api_key=API_KEY)

QUESTION = ("一个水池，甲管单独 6 小时注满，乙管单独 4 小时注满，"
            "两管同开多久注满？")


def ask(effort: str) -> None:
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": QUESTION}],
        temperature=0.9,
        top_p=1.0,
        extra_body={"chat_template_kwargs": {"reasoning_effort": effort}},
    )
    msg = resp.choices[0].message

    print(f"\n=== reasoning_effort = {effort} ===")
    if msg.reasoning_content:
        print("[thinking]\n", msg.reasoning_content.strip())
    else:
        print("[thinking] (disabled / empty)")
    print("[answer]\n", msg.content.strip())


if __name__ == "__main__":
    ask("high")       # thinking ON  -> reasoning_content populated
    ask("no_think")   # thinking OFF -> reasoning_content is None


"""
Sample output
=============

=== reasoning_effort = high ===
[thinking]
设水池总量为 1。甲效率 = 1/6，乙效率 = 1/4，合效率 = 1/6 + 1/4 = 5/12。
所需时间 = 1 / (5/12) = 12/5 = 2.4 小时 = 2 小时 24 分钟。
[answer]
两管同开需要 2.4 小时（即 2 小时 24 分钟）注满。

=== reasoning_effort = no_think ===
[thinking] (disabled / empty)
[answer]
两管同开需要 2.4 小时注满。
"""
