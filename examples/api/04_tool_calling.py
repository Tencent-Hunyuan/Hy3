"""Hy3 tool calling: inspect one call, then run a bounded tool loop."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from _client import get_client, model_name, print_completion_metadata

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询指定城市的示例天气数据",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名"},
                },
                "required": ["city"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_local_time",
            "description": "查询指定城市的示例本地时间",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名"},
                },
                "required": ["city"],
                "additionalProperties": False,
            },
        },
    },
]


def get_weather(city: str) -> dict[str, Any]:
    return {"city": city, "temperature_c": 26, "condition": "晴（示例数据）"}


def get_local_time(city: str) -> dict[str, Any]:
    return {"city": city, "local_time": "14:30", "source": "示例数据"}


FUNCTIONS: dict[str, Callable[..., dict[str, Any]]] = {
    "get_weather": get_weather,
    "get_local_time": get_local_time,
}


def execute_tool(name: str, arguments: str) -> dict[str, Any]:
    if name not in FUNCTIONS:
        return {"ok": False, "error": f"unknown tool: {name}"}
    try:
        parsed = json.loads(arguments)
        if not isinstance(parsed, dict):
            raise TypeError("arguments must be a JSON object")
        return {"ok": True, "result": FUNCTIONS[name](**parsed)}
    except (json.JSONDecodeError, TypeError, ValueError) as exc:
        return {"ok": False, "error": str(exc)}


def inspect_one_call() -> None:
    client = get_client()
    response = client.chat.completions.create(
        model=model_name(),
        messages=[{"role": "user", "content": "查询深圳天气。"}],
        tools=TOOLS,
        tool_choice={"type": "function", "function": {"name": "get_weather"}},
        parallel_tool_calls=False,
        temperature=0.9,
        top_p=1.0,
        max_tokens=256,
    )
    message = response.choices[0].message

    print("=== one tool-call response ===")
    for call in message.tool_calls or []:
        print(f"id: {call.id}")
        print(f"name: {call.function.name}")
        print(f"arguments: {call.function.arguments}")
    print_completion_metadata(response)


def run_tool_loop(max_rounds: int = 5) -> None:
    client = get_client()
    messages: list[Any] = [
        {
            "role": "user",
            "content": "深圳现在天气如何、当地几点？结合结果给出一句出行建议。",
        }
    ]

    print("\n=== multi-round tool loop ===")
    for round_number in range(1, max_rounds + 1):
        response = client.chat.completions.create(
            model=model_name(),
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            parallel_tool_calls=False,
            temperature=0.9,
            top_p=1.0,
            max_tokens=512,
        )
        message = response.choices[0].message
        calls = message.tool_calls or []
        print(
            f"round={round_number}, "
            f"finish_reason={response.choices[0].finish_reason}, "
            f"tool_calls={len(calls)}"
        )

        if not calls:
            print(f"final answer: {message.content or ''}")
            print_completion_metadata(response)
            return

        messages.append(message.model_dump(exclude_none=True))
        for call in calls:
            result = execute_tool(call.function.name, call.function.arguments)
            print(
                f"execute {call.function.name}: {json.dumps(result, ensure_ascii=False)}"
            )
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": json.dumps(result, ensure_ascii=False),
                }
            )

    raise RuntimeError(f"tool loop exceeded {max_rounds} rounds")


if __name__ == "__main__":
    inspect_one_call()
    run_tool_loop()
