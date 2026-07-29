"""对比 Hy3 直接回答与深度思考模式。"""

from __future__ import annotations

import argparse
from typing import Any

from common import Hy3Config, create_client, print_json, to_dict
from fixtures import reasoning_response


def parse_reasoning(response: Any) -> dict[str, Any]:
    data = to_dict(response)
    message = data["choices"][0]["message"]
    return {
        "answer": message.get("content", ""),
        "reasoning_content": message.get("reasoning_content"),
        "reasoning_tokens": (
            (data.get("usage") or {}).get("completion_tokens_details") or {}
        ).get("reasoning_tokens"),
        "usage": data.get("usage"),
    }


def invoke(
    client: Any, config: Hy3Config, *, enabled: bool, demo: bool
) -> dict[str, Any]:
    if demo:
        return parse_reasoning(reasoning_response(enabled))
    request = {
        "model": config.model,
        "messages": [
            {
                "role": "user",
                "content": "设计一个显微图像分析流程，并说明为什么必须先做数据质量检查。",
            }
        ],
        "max_tokens": 2048 if enabled else 512,
        "extra_body": {
            "thinking": {"type": "enabled" if enabled else "disabled"},
            **({"reasoning_effort": "high"} if enabled else {}),
        },
    }
    return parse_reasoning(client.chat.completions.create(**request))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    config = Hy3Config.from_env(require_key=not args.demo)
    client = None if args.demo else create_client(config, timeout=180)
    print_json(
        {
            "thinking_disabled": invoke(client, config, enabled=False, demo=args.demo),
            "thinking_enabled_high": invoke(
                client, config, enabled=True, demo=args.demo
            ),
            "note": "推理 token 与最终回答共享 max_tokens；生产日志应按数据策略决定是否保存 reasoning_content。",
        }
    )


if __name__ == "__main__":
    main()
