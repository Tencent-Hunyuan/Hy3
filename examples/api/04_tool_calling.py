"""Run one or more Hy3 tool calls in a bounded conversation loop.

The weather function deliberately returns local demo data. Replace it with a
real service before production use.

Run from the repository root:
    python examples/api/04_tool_calling.py
"""

from __future__ import annotations

import json
from typing import Any, Callable

from common import (
    Hy3Config,
    assistant_message_dict,
    create_client,
    print_json,
    reasoning_extra_body,
    to_plain,
    value,
)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询指定城市的演示天气数据。",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称，例如深圳。",
                    }
                },
                "required": ["city"],
                "additionalProperties": False,
            },
        },
    }
]


def get_weather(city: str) -> dict[str, Any]:
    """Return deterministic demo data; this function performs no network I/O."""
    return {
        "city": city,
        "temperature_c": 28,
        "condition": "晴（演示数据）",
    }


TOOL_HANDLERS: dict[str, Callable[..., Any]] = {"get_weather": get_weather}


def execute_tool_call(call: Any) -> dict[str, Any]:
    function = value(call, "function")
    name = value(function, "name")
    if name not in TOOL_HANDLERS:
        raise ValueError(f"Refusing unknown tool: {name!r}")

    raw_arguments = value(function, "arguments", "{}")
    try:
        arguments = json.loads(raw_arguments)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Tool {name!r} returned invalid JSON arguments") from exc
    if not isinstance(arguments, dict):
        raise ValueError(f"Tool {name!r} arguments must be a JSON object")
    if set(arguments) != {"city"} or not isinstance(arguments["city"], str):
        raise ValueError("get_weather requires exactly one string field: city")

    result = TOOL_HANDLERS[name](**arguments)
    return {
        "role": "tool",
        "tool_call_id": value(call, "id"),
        "content": json.dumps(result, ensure_ascii=False),
    }


def run_tool_loop(client: Any, config: Hy3Config, *, max_rounds: int = 6) -> str:
    messages: list[dict[str, Any]] = [
        {
            "role": "user",
            "content": "请查询深圳和北京的天气，再用一句话比较。"
            "天气工具返回的是演示数据。",
        }
    ]

    for round_number in range(1, max_rounds + 1):
        request = {
            "model": config.model,
            "messages": messages,
            "tools": TOOLS,
            "tool_choice": "auto",
            "temperature": 0.9,
            "top_p": 1.0,
            "max_tokens": 1024,
            "extra_body": reasoning_extra_body(config, enabled=True, effort="low"),
        }
        print_json(f"Round {round_number} request", request)
        completion = client.chat.completions.create(**request)
        choices = value(completion, "choices", [])
        if not choices:
            raise RuntimeError("Tool completion did not contain a choice")
        message = value(choices[0], "message")
        messages.append(assistant_message_dict(message))
        tool_calls = value(message, "tool_calls", []) or []

        print_json(
            f"Round {round_number} assistant response",
            {
                "content": value(message, "content"),
                "reasoning_content": value(message, "reasoning_content"),
                "tool_calls": to_plain(tool_calls),
                "finish_reason": value(choices[0], "finish_reason"),
            },
        )

        if not tool_calls:
            final_content = value(message, "content")
            if not final_content:
                raise RuntimeError("Hy3 stopped without a final answer")
            return final_content

        for call in tool_calls:
            tool_message = execute_tool_call(call)
            print_json("Local tool result", tool_message)
            messages.append(tool_message)

    raise RuntimeError(f"Tool loop exceeded the safety limit of {max_rounds} rounds")


def main() -> None:
    config = Hy3Config.from_env()
    client = create_client(config)
    final_answer = run_tool_loop(client, config)
    print(f"\nFinal answer: {final_answer}")


if __name__ == "__main__":
    main()
