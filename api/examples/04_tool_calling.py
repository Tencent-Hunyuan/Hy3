"""Hy3 tool calling example with a bounded multi-round loop."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

try:
    from api.examples.common import (
        Hy3Settings,
        create_client,
        reasoning_extra_body,
        usage_to_dict,
    )
except ModuleNotFoundError:
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from api.examples.common import (
        Hy3Settings,
        create_client,
        reasoning_extra_body,
        usage_to_dict,
    )


WEATHER_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "获取指定地点的当前天气。",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "城市名称，例如广州。",
                    }
                },
                "required": ["location"],
                "additionalProperties": False,
            },
        },
    }
]


def _assistant_message_to_dict(message: Any) -> dict[str, Any]:
    if hasattr(message, "model_dump"):
        return message.model_dump(exclude_none=True)
    result: dict[str, Any] = {
        "role": "assistant",
        "content": getattr(message, "content", None),
    }
    reasoning = getattr(message, "reasoning_content", None)
    if reasoning is not None:
        result["reasoning_content"] = reasoning
    tool_calls = getattr(message, "tool_calls", None)
    if tool_calls:
        result["tool_calls"] = [
            {
                "id": call.id,
                "type": getattr(call, "type", "function"),
                "function": {
                    "name": call.function.name,
                    "arguments": call.function.arguments,
                },
            }
            for call in tool_calls
        ]
    return {key: value for key, value in result.items() if value is not None}


def _execute_tool(
    tool_call: Any,
    tool_registry: dict[str, Callable[..., Any]],
) -> dict[str, Any]:
    name = tool_call.function.name
    try:
        arguments = json.loads(tool_call.function.arguments or "{}")
    except json.JSONDecodeError as error:
        return {"error": f"Invalid JSON arguments for {name}: {error.msg}"}

    tool = tool_registry.get(name)
    if tool is None:
        return {"error": f"Unknown tool: {name}"}
    try:
        return {"result": tool(**arguments)}
    except Exception as error:
        return {"error": f"{type(error).__name__}: {error}"}


def request_tool_calls(
    client: Any,
    settings: Hy3Settings,
    *,
    user_prompt: str,
    tools: list[dict[str, Any]],
) -> dict[str, Any]:
    """Send one request and expose the model's requested tools without executing them."""

    response = client.chat.completions.create(
        model=settings.model,
        messages=[{"role": "user", "content": user_prompt}],
        tools=tools,
        tool_choice="auto",
        temperature=0.9,
        top_p=1.0,
        max_tokens=4096,
        extra_body=reasoning_extra_body("high", settings.provider),
    )
    choice = response.choices[0]
    return {
        "assistant_message": _assistant_message_to_dict(choice.message),
        "finish_reason": choice.finish_reason,
        "usage": usage_to_dict(response.usage),
    }


def run_tool_loop(
    client: Any,
    settings: Hy3Settings,
    *,
    user_prompt: str,
    tools: list[dict[str, Any]],
    tool_registry: dict[str, Callable[..., Any]],
    max_rounds: int = 4,
) -> dict[str, Any]:
    """Run model-tool-model turns until the model produces a final answer."""

    if max_rounds < 1:
        raise ValueError("max_rounds must be at least 1")

    messages: list[dict[str, Any]] = [
        {"role": "user", "content": user_prompt}
    ]
    for round_number in range(1, max_rounds + 1):
        response = client.chat.completions.create(
            model=settings.model,
            messages=messages,
            tools=tools,
            tool_choice="auto",
            temperature=0.9,
            top_p=1.0,
            max_tokens=4096,
            extra_body=reasoning_extra_body("high", settings.provider),
        )
        message = response.choices[0].message
        messages.append(_assistant_message_to_dict(message))

        tool_calls = getattr(message, "tool_calls", None) or []
        if not tool_calls:
            return {
                "content": message.content,
                "rounds": round_number,
                "messages": messages,
                "finish_reason": response.choices[0].finish_reason,
                "usage": usage_to_dict(response.usage),
            }

        for tool_call in tool_calls:
            tool_result = _execute_tool(tool_call, tool_registry)
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(tool_result, ensure_ascii=False),
                }
            )

    raise RuntimeError(f"maximum tool rounds exceeded: {max_rounds}")


def get_weather(location: str) -> dict[str, Any]:
    """Return deterministic demo data; replace this with a real weather API."""

    demo_data = {
        "广州": {"temperature": 30, "condition": "晴", "humidity": 68},
        "北京": {"temperature": 27, "condition": "多云", "humidity": 45},
        "上海": {"temperature": 29, "condition": "小雨", "humidity": 76},
    }
    return {
        "location": location,
        **demo_data.get(
            location,
            {"temperature": None, "condition": "暂无数据", "humidity": None},
        ),
    }


def main() -> None:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    settings = Hy3Settings.from_env()
    client = create_client(settings)
    result = run_tool_loop(
        client,
        settings,
        user_prompt="查询广州和北京的天气，并比较哪里更适合户外活动。",
        tools=WEATHER_TOOLS,
        tool_registry={"get_weather": get_weather},
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
