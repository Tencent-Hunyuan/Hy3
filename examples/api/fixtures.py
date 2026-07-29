"""不访问网络的脱敏回放数据，用于 --demo 与单元测试。"""

from __future__ import annotations

from copy import deepcopy
from typing import Any


def basic_response(
    content: str = "API 是让不同软件按约定交换能力和数据的接口。",
) -> dict[str, Any]:
    return {
        "id": "chatcmpl_demo_redacted",
        "object": "chat.completion",
        "created": 1785312000,
        "model": "hy3",
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 18, "completion_tokens": 22, "total_tokens": 40},
    }


def streaming_chunks() -> list[dict[str, Any]]:
    chunks = [
        {
            "id": "chatcmpl_demo_redacted",
            "object": "chat.completion.chunk",
            "choices": [
                {"index": 0, "delta": {"role": "assistant"}, "finish_reason": None}
            ],
        },
        {
            "id": "chatcmpl_demo_redacted",
            "object": "chat.completion.chunk",
            "choices": [
                {"index": 0, "delta": {"content": "线粒体"}, "finish_reason": None}
            ],
        },
        {
            "id": "chatcmpl_demo_redacted",
            "object": "chat.completion.chunk",
            "choices": [
                {
                    "index": 0,
                    "delta": {"content": "是细胞能量代谢的重要枢纽。"},
                    "finish_reason": None,
                }
            ],
        },
        {
            "id": "chatcmpl_demo_redacted",
            "object": "chat.completion.chunk",
            "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
        },
        {
            "id": "chatcmpl_demo_redacted",
            "object": "chat.completion.chunk",
            "choices": [],
            "usage": {"prompt_tokens": 20, "completion_tokens": 18, "total_tokens": 38},
        },
    ]
    return deepcopy(chunks)


def tool_call_response() -> dict[str, Any]:
    return {
        "id": "chatcmpl_demo_tool",
        "object": "chat.completion",
        "model": "hy3",
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [
                        {
                            "id": "call_dilution_1",
                            "type": "function",
                            "function": {
                                "name": "calculate_dilution",
                                "arguments": '{"stock_mm": 10, "target_um": 25, "final_volume_ml": 2}',
                            },
                        }
                    ],
                },
                "finish_reason": "tool_calls",
            }
        ],
        "usage": {"prompt_tokens": 146, "completion_tokens": 34, "total_tokens": 180},
    }


def tool_final_response() -> dict[str, Any]:
    return basic_response("需要加入 5.0 µL 的 10 mM 储备液，再补足溶剂至 2 mL。")


def reasoning_response(enabled: bool) -> dict[str, Any]:
    response = basic_response("建议先校验通道与像素标定，再进行分割和逐细胞统计。")
    if enabled:
        response["choices"][0]["message"]["reasoning_content"] = (
            "先识别任务依赖：数据校验是后续定量结果可信的前提。"
        )
        response["usage"]["completion_tokens_details"] = {"reasoning_tokens": 28}
    return response
