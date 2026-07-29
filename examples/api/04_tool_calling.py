"""Hy3 Function Calling：一次调用与有界多轮工具循环。"""

from __future__ import annotations

import argparse
import json
from typing import Any

from common import Hy3Config, create_client, print_json, to_dict
from fixtures import tool_call_response, tool_final_response

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "calculate_dilution",
            "description": "根据储备液浓度、目标浓度和终体积计算需加入的储备液体积。",
            "parameters": {
                "type": "object",
                "properties": {
                    "stock_mm": {"type": "number", "exclusiveMinimum": 0},
                    "target_um": {"type": "number", "exclusiveMinimum": 0},
                    "final_volume_ml": {"type": "number", "exclusiveMinimum": 0},
                },
                "required": ["stock_mm", "target_um", "final_volume_ml"],
                "additionalProperties": False,
            },
        },
    }
]


def calculate_dilution(
    stock_mm: float, target_um: float, final_volume_ml: float
) -> dict[str, float]:
    if min(stock_mm, target_um, final_volume_ml) <= 0:
        raise ValueError("浓度和体积必须为正数")
    stock_ul = target_um * final_volume_ml / stock_mm
    if stock_ul > final_volume_ml * 1000:
        raise ValueError("目标浓度高于储备液可达到的浓度")
    return {"stock_volume_ul": round(stock_ul, 4), "final_volume_ml": final_volume_ml}


def dispatch(name: str, raw_arguments: str) -> dict[str, Any]:
    if name != "calculate_dilution":
        raise ValueError(f"未注册工具：{name}")
    arguments = json.loads(raw_arguments)
    allowed = {"stock_mm", "target_um", "final_volume_ml"}
    if set(arguments) != allowed:
        raise ValueError("工具参数必须完整且不得包含额外字段")
    return calculate_dilution(**arguments)


def run_tool_loop(
    client: Any, config: Hy3Config, *, demo: bool, max_rounds: int = 4
) -> dict[str, Any]:
    messages: list[dict[str, Any]] = [
        {
            "role": "user",
            "content": "用 10 mM 储备液配制 2 mL、25 µM 工作液，需要加入多少储备液？",
        }
    ]
    trace: list[dict[str, Any]] = []

    for round_index in range(max_rounds):
        if demo:
            response = (
                tool_call_response() if round_index == 0 else tool_final_response()
            )
        else:
            response = client.chat.completions.create(
                model=config.model,
                messages=messages,
                tools=TOOLS,
                tool_choice="auto",
                parallel_tool_calls=False,
                max_tokens=512,
                extra_body={"thinking": {"type": "disabled"}},
            )
        data = to_dict(response)
        message = data["choices"][0]["message"]
        tool_calls = message.get("tool_calls") or []
        messages.append(message)
        if not tool_calls:
            return {"answer": message.get("content", ""), "tool_trace": trace}

        for tool_call in tool_calls:
            function = tool_call["function"]
            result = dispatch(function["name"], function["arguments"])
            trace.append(
                {
                    "tool": function["name"],
                    "arguments": json.loads(function["arguments"]),
                    "result": result,
                }
            )
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call["id"],
                    "content": json.dumps(result, ensure_ascii=False),
                }
            )
    raise RuntimeError(f"工具循环超过 {max_rounds} 轮，已安全停止")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    config = Hy3Config.from_env(require_key=not args.demo)
    client = None if args.demo else create_client(config)
    print_json(run_tool_loop(client, config, demo=args.demo))


if __name__ == "__main__":
    main()
