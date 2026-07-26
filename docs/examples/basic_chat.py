"""Example 1 · Basic Chat (single-turn & multi-turn).

Run:  python basic_chat.py
Env:  HY3_BASE_URL, HY3_API_KEY, HY3_MODEL
"""
import os
from openai import OpenAI

client = OpenAI(
    base_url=os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
    api_key=os.getenv("HY3_API_KEY", "EMPTY"),
)
MODEL = os.getenv("HY3_MODEL", "hy3")


def chat(messages):
    return client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=0.9,
        extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}},
    )


# 单轮
r1 = chat([{"role": "user", "content": "请用通俗的语言，用三句话介绍什么是 MoE（混合专家）大模型。"}])
print("单轮：", r1.choices[0].message.content)

# 多轮：把历史拼进 messages
history = [
    {"role": "user", "content": "请用通俗的语言，用三句话介绍什么是 MoE（混合专家）大模型。"},
    {"role": "assistant", "content": r1.choices[0].message.content},
    {"role": "user", "content": "相比稠密模型，它的主要优势是什么？"},
]
r2 = chat(history)
print("多轮：", r2.choices[0].message.content)
print("usage：", r2.usage)
