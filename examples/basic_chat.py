"""Basic single-turn and multi-turn Hy3 chat.

Run from the repository root:
    python examples/basic_chat.py
"""

import os
from openai import OpenAI

client = OpenAI(
    base_url=os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
    api_key=os.getenv("HY3_API_KEY", "EMPTY"),
)
model = os.getenv("HY3_MODEL", "hy3")
request_options = {
    "temperature": 0.9,
    "top_p": 1.0,
    "max_tokens": 128,
    "extra_body": {"chat_template_kwargs": {"reasoning_effort": "no_think"}},
}

single = client.chat.completions.create(
    model=model,
    messages=[{"role": "user", "content": "用一句话介绍 Hy3。"}],
    **request_options,
)
print("single-turn:", single.choices[0].message.content)
print("single-turn finish_reason:", single.choices[0].finish_reason)

messages = [
    {"role": "system", "content": "你是一个简洁的助手。"},
    {"role": "user", "content": "我喜欢柑橘味饮品。推荐一种。"},
    {"role": "assistant", "content": "可以试试橙汁苏打。"},
    {"role": "user", "content": "请给出一个不超过十字的推荐理由。"},
]
multi = client.chat.completions.create(model=model, messages=messages, **request_options)
print("multi-turn:", multi.choices[0].message.content)
print("multi-turn response_id:", multi.id)

# Example output (wording varies):
# single-turn: Hy3 是腾讯混元团队推出的混合专家模型。
# multi-turn: 清爽且果香自然。
# multi-turn response_id: chatcmpl-...
