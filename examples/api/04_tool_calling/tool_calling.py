#!/usr/bin/env python3
"""04 – Tool calling: one-shot + multi-round tool loop."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.client import get_client, get_model, print_message

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询指定城市的当前天气",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名，例如：深圳、北京",
                    }
                },
                "required": ["city"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add",
            "description": "计算两个整数之和",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "integer"},
                    "b": {"type": "integer"},
                },
                "required": ["a", "b"],
            },
        },
    },
]


def run_tool(name: str, arguments: str) -> str:
    args = json.loads(arguments or "{}")
    if name == "get_weather":
        city = args.get("city", "")
        return json.dumps(
            {"city": city, "weather": "多云", "temperature_c": "7~13"},
            ensure_ascii=False,
        )
    if name == "add":
        return str(int(args["a"]) + int(args["b"]))
    return json.dumps({"error": f"unknown tool {name}"})


def assistant_to_dict(msg: Any) -> dict:
    """Serialize assistant message, preserving reasoning_content for interleaved thinking."""
    data: dict[str, Any] = {
        "role": "assistant",
        "content": msg.content,
    }
    reasoning = getattr(msg, "reasoning_content", None)
    if reasoning:
        data["reasoning_content"] = reasoning
    if msg.tool_calls:
        data["tool_calls"] = [
            {
                "id": tc.id,
                "type": tc.type,
                "function": {
                    "name": tc.function.name,
                    "arguments": tc.function.arguments,
                },
            }
            for tc in msg.tool_calls
        ]
    return data


def one_shot_tool_call() -> None:
    client = get_client()
    model = get_model()
    messages = [{"role": "user", "content": "深圳今天天气怎么样？"}]
    print("=== One-shot: model proposes tool_calls ===")
    print(json.dumps({"messages": messages, "tools": TOOLS[:1]}, ensure_ascii=False, indent=2))

    resp = client.chat.completions.create(
        model=model,
        messages=messages,
        tools=TOOLS[:1],
        tool_choice="auto",
        temperature=0.9,
    )
    msg = resp.choices[0].message
    print("finish_reason:", resp.choices[0].finish_reason)
    print_message(msg)


def tool_loop(max_rounds: int = 5) -> None:
    client = get_client()
    model = get_model()
    messages: list[dict[str, Any]] = [
        {
            "role": "user",
            "content": "先查深圳天气，再计算 17+25，最后用一句话总结。",
        }
    ]
    print("\n=== Multi-round tool loop ===")

    for round_idx in range(1, max_rounds + 1):
        print(f"\n--- Round {round_idx} request messages ---")
        print(json.dumps(messages, ensure_ascii=False, indent=2))

        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            temperature=0.9,
        )
        msg = resp.choices[0].message
        print(f"--- Round {round_idx} response ---")
        print("finish_reason:", resp.choices[0].finish_reason)
        print_message(msg)

        messages.append(assistant_to_dict(msg))

        if not msg.tool_calls:
            print("\n=== Final answer ===")
            print(msg.content)
            return

        for tc in msg.tool_calls:
            result = run_tool(tc.function.name, tc.function.arguments)
            print(f"tool exec {tc.function.name} -> {result}")
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": result,
                }
            )

    print("Reached max_rounds without a final answer.")


if __name__ == "__main__":
    one_shot_tool_call()
    tool_loop()
