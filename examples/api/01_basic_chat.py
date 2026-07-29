"""Hy3 单轮与多轮基础对话。"""

from __future__ import annotations

import argparse
from typing import Any

from common import Hy3Config, create_client, print_json, to_dict
from fixtures import basic_response


def parse_response(response: Any) -> dict[str, Any]:
    data = to_dict(response)
    choice = data["choices"][0]
    return {
        "answer": choice["message"].get("content", ""),
        "finish_reason": choice.get("finish_reason"),
        "usage": data.get("usage"),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="使用脱敏夹具，不访问网络")
    args = parser.parse_args()
    config = Hy3Config.from_env(require_key=not args.demo)

    first_request = {
        "model": config.model,
        "messages": [{"role": "user", "content": "用一句话解释什么是 API。"}],
        "temperature": 0.2,
        "max_tokens": 256,
        "extra_body": {"thinking": {"type": "disabled"}},
    }
    if args.demo:
        first_response = basic_response()
    else:
        first_response = create_client(config).chat.completions.create(**first_request)
    first = parse_response(first_response)
    print("单轮：")
    print_json(first)

    messages = [
        {"role": "user", "content": "什么是荧光寿命成像？"},
        {"role": "assistant", "content": "它通过荧光衰减时间反映分子微环境。"},
        {"role": "user", "content": "请再用一句话说明它与普通强度成像的区别。"},
    ]
    second_request = {
        "model": config.model,
        "messages": messages,
        "temperature": 0.2,
        "max_tokens": 256,
        "extra_body": {"thinking": {"type": "disabled"}},
    }
    if args.demo:
        second_response = basic_response(
            "强度成像比较亮度，寿命成像比较激发后发光持续时间。"
        )
    else:
        second_response = create_client(config).chat.completions.create(
            **second_request
        )
    print("多轮：")
    print_json(parse_response(second_response))


if __name__ == "__main__":
    main()
