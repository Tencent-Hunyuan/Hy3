"""
Hy3 API - Example 1: Basic Chat (single-turn & multi-turn)

Prerequisites:
  pip install openai
  A running local Hy3 server (vLLM / SGLang) exposing an OpenAI-compatible API.

Key facts (from repo README):
  - Base URL: http://127.0.0.1:8000/v1
  - API Key : EMPTY   (no auth for local deployment)
  - Model   : hy3
"""

import os
from openai import OpenAI

BASE_URL = os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1")
API_KEY = os.getenv("HY3_API_KEY", "EMPTY")
MODEL = "hy3"

# Recommended sampling params from the repo: temperature=0.9, top_p=1.0
client = OpenAI(base_url=BASE_URL, api_key=API_KEY)


def single_turn() -> None:
    """One question -> one answer."""
    messages = [
        {"role": "user", "content": "用一句话解释什么是混合专家（MoE）模型。"}
    ]

    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=0.9,
        top_p=1.0,
    )

    # ---- response parsing ----
    choice = response.choices[0]
    answer = choice.message.content
    finish_reason = choice.finish_reason
    usage = response.usage  # may be None on servers that omit usage

    print("=== Single-turn ===")
    print(answer)
    if usage is not None:
        print(f"[finish_reason={finish_reason}] "
              f"[usage: prompt={usage.prompt_tokens}, completion={usage.completion_tokens}]")
    else:
        print(f"[finish_reason={finish_reason}] [usage: not reported by server]")


def multi_turn() -> None:
    """Keep conversation history so the model can use prior context."""
    messages = [
        {"role": "user", "content": "我们接下来用中文讨论 Python 的装饰器。"},
    ]

    # Turn 1
    r1 = client.chat.completions.create(
        model=MODEL, messages=messages, temperature=0.9, top_p=1.0
    )
    assistant_msg = r1.choices[0].message.content
    messages.append({"role": "assistant", "content": assistant_msg})  # preserve history
    messages.append({"role": "user", "content": "给我一个缓存函数结果的装饰器示例。"})

    # Turn 2 (model sees the full history)
    r2 = client.chat.completions.create(
        model=MODEL, messages=messages, temperature=0.9, top_p=1.0
    )
    followup = r2.choices[0].message.content
    messages.append({"role": "assistant", "content": followup})

    print("\n=== Multi-turn ===")
    print("Assistant (turn 1):", assistant_msg)
    print("Assistant (turn 2):", followup)


if __name__ == "__main__":
    single_turn()
    multi_turn()


"""
Sample output
=============

=== Single-turn ===
混合专家（MoE）模型是一种稀疏激活的神经网络架构：每个输入只由少数几个"专家"子网络处理，
从而在总参数量很大的同时，保持较低的单样本计算成本。
[finish_reason=stop] [usage: prompt=15, completion=58]

=== Multi-turn ===
Assistant (turn 1): 好的，我们全程用中文讨论。装饰器是 Python 中用于修改函数或类行为的语法糖。
Assistant (turn 2): 下面是一个用字典缓存函数结果的装饰器示例：...（代码略）
"""
