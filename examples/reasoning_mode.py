"""Compare Hy3 direct-answer and reasoning modes.

Run from the repository root:
    python examples/reasoning_mode.py
"""

import os
from openai import OpenAI

client = OpenAI(
    base_url=os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
    api_key=os.getenv("HY3_API_KEY", "EMPTY"),
)
model = os.getenv("HY3_MODEL", "hy3")
question = "一个商品原价 200 元，先打八折再减 10 元，最终价格是多少？"


def ask(reasoning_effort):
    return client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": question}],
        temperature=0.3,
        top_p=1.0,
        max_tokens=256,
        extra_body={"chat_template_kwargs": {"reasoning_effort": reasoning_effort}},
    )

for mode in ("no_think", "high"):
    response = ask(mode)
    message = response.choices[0].message
    print(f"[{mode}] content: {message.content}")
    # Some gateways expose reasoning separately; do not assume this field exists.
    reasoning = getattr(message, "reasoning_content", None)
    if reasoning:
        print(f"[{mode}] reasoning_content: {reasoning}")
    print(f"[{mode}] finish_reason: {response.choices[0].finish_reason}\n")

# Example output (the exact field and wording depend on the serving stack):
# [no_think] content: 最终价格是 150 元。
# [no_think] finish_reason: stop
# [high] content: 先计算 200×0.8=160，再计算 160-10=150，所以最终价格是 150 元。
# [high] reasoning_content: ...
# [high] finish_reason: stop
