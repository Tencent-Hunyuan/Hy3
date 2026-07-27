"""Stream a Hy3 response and parse every chunk safely.

Run from the repository root:
    python examples/api/02_streaming.py
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from common import (
    Hy3Config,
    StreamAccumulator,
    create_client,
    print_json,
    reasoning_extra_body,
)


def build_request(config: Hy3Config) -> dict[str, Any]:
    return {
        "model": config.model,
        "messages": [{"role": "user", "content": "请用三句话解释什么是 MoE 模型。"}],
        "temperature": 0.9,
        "top_p": 1.0,
        "max_tokens": 512,
        "stream": True,
        "stream_options": {"include_usage": True},
        "extra_body": reasoning_extra_body(config, enabled=False),
    }


def consume_stream(chunks: Iterable[Any]) -> dict[str, Any]:
    accumulator = StreamAccumulator()
    print("\nContent: ", end="", flush=True)
    for chunk in chunks:
        update = accumulator.add_chunk(chunk)
        if update.content:
            print(update.content, end="", flush=True)
    print()
    result = accumulator.result()
    print_json("Parsed stream", result)
    return result


def main() -> None:
    config = Hy3Config.from_env()
    client = create_client(config)
    request = build_request(config)
    print_json("Streaming request", request)
    consume_stream(client.chat.completions.create(**request))


if __name__ == "__main__":
    main()
