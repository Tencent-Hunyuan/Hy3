"""Example 5 · Reasoning mode on/off comparison.

Run:  python reasoning_mode.py
"""
import os
from openai import OpenAI

client = OpenAI(
    base_url=os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
    api_key=os.getenv("HY3_API_KEY", "EMPTY"),
)
MODEL = os.getenv("HY3_MODEL", "hy3")
QUESTION = "一个水池，甲管 6 小时注满，乙管 4 小时放空，两管齐开几小时注满？"

for mode in ("no_think", "high"):
    r = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": QUESTION}],
        temperature=0.9,
        extra_body={"chat_template_kwargs": {"reasoning_effort": mode}},
    )
    m = r.choices[0].message
    if mode == "high" and getattr(m, "reasoning_content", None):
        print(f"[{mode}] 思考过程:\n{m.reasoning_content}\n")
    print(f"[{mode}] 回答: {m.content}\n")
