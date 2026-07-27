"""Single-turn and multi-turn Hy3 chat.

Run from the repository root:
    python examples/api/01_basic_chat.py
"""

from __future__ import annotations

from typing import Any

from common import (
    Hy3Config,
    completion_summary,
    create_client,
    print_json,
    reasoning_extra_body,
)


def build_request(config: Hy3Config, messages: list[dict[str, str]]) -> dict[str, Any]:
    return {
        "model": config.model,
        "messages": [dict(message) for message in messages],
        "temperature": 0.9,
        "top_p": 1.0,
        "max_tokens": 512,
        "extra_body": reasoning_extra_body(config, enabled=False),
    }


def main() -> None:
    config = Hy3Config.from_env()
    client = create_client(config)
    messages = [{"role": "user", "content": "请用一句话介绍你自己。"}]

    first_request = build_request(config, messages)
    print_json("Single-turn request", first_request)
    first = completion_summary(client.chat.completions.create(**first_request))
    print_json("Single-turn response", first)

    messages.extend(
        [
            {"role": "assistant", "content": first["content"] or ""},
            {"role": "user", "content": "请列出你最擅长的三类开发任务。"},
        ]
    )
    second_request = build_request(config, messages)
    print_json("Multi-turn request", second_request)
    second = completion_summary(client.chat.completions.create(**second_request))
    print_json("Multi-turn response", second)


if __name__ == "__main__":
    main()
