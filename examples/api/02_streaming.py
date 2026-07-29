"""Hy3 流式请求与逐 chunk 解析。"""

from __future__ import annotations

import argparse
from collections.abc import Iterable
from typing import Any

from common import Hy3Config, create_client, get_field, print_json, to_dict
from fixtures import streaming_chunks


def consume_stream(chunks: Iterable[Any]) -> dict[str, Any]:
    parts: list[str] = []
    usage = None
    finish_reason = None

    for chunk in chunks:
        data = to_dict(chunk)
        if data.get("usage"):
            usage = data["usage"]
        choices = data.get("choices") or []
        if not choices:
            continue
        choice = choices[0]
        delta = get_field(choice, "delta", {}) or {}
        content = get_field(delta, "content", "") or ""
        if content:
            print(content, end="", flush=True)
            parts.append(content)
        finish_reason = get_field(choice, "finish_reason", finish_reason)

    print()
    return {"answer": "".join(parts), "finish_reason": finish_reason, "usage": usage}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    config = Hy3Config.from_env(require_key=not args.demo)
    request = {
        "model": config.model,
        "messages": [{"role": "user", "content": "用一句话说明线粒体的作用。"}],
        "stream": True,
        "stream_options": {"include_usage": True},
        "max_tokens": 256,
        "extra_body": {"thinking": {"type": "disabled"}},
    }
    chunks = (
        streaming_chunks()
        if args.demo
        else create_client(config).chat.completions.create(**request)
    )
    print_json(consume_stream(chunks))


if __name__ == "__main__":
    main()
