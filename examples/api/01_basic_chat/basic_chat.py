#!/usr/bin/env python3
"""01 – Basic chat: single-turn and multi-turn conversations."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.client import get_client, get_model, print_message


def single_turn() -> None:
    client = get_client()
    model = get_model()
    messages = [
        {"role": "user", "content": "你好！请用一句话介绍你自己。"},
    ]
    print("=== Single-turn request ===")
    print(json.dumps({"model": model, "messages": messages, "temperature": 0.9}, ensure_ascii=False, indent=2))

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.9,
        top_p=1.0,
    )
    print("\n=== Response parse ===")
    print(f"id={response.id} finish_reason={response.choices[0].finish_reason}")
    print_message(response.choices[0].message)
    print("usage:", response.usage)


def multi_turn() -> None:
    client = get_client()
    model = get_model()
    messages = [
        {"role": "system", "content": "你是一名简洁的 Python 编程助手。"},
        {"role": "user", "content": "如何用 Python 读取 JSON 文件？"},
        {
            "role": "assistant",
            "content": "使用内置 json 模块：import json; with open('data.json') as f: data = json.load(f)",
        },
        {"role": "user", "content": "如果文件很大该怎么办？"},
    ]
    print("\n=== Multi-turn request ===")
    print(json.dumps({"model": model, "messages": messages}, ensure_ascii=False, indent=2))

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.9,
        top_p=1.0,
    )
    print("\n=== Response parse ===")
    print(f"id={response.id} finish_reason={response.choices[0].finish_reason}")
    print_message(response.choices[0].message)
    print("usage:", response.usage)


if __name__ == "__main__":
    single_turn()
    multi_turn()
