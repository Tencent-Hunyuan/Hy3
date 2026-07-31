#!/usr/bin/env python3
"""02 – Streaming chat with per-chunk parsing."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.client import get_client, get_model


def main() -> None:
    client = get_client()
    model = get_model()
    messages = [{"role": "user", "content": "用三句话介绍混合专家（MoE）模型。"}]

    print("=== Streaming request ===")
    print(
        json.dumps(
            {
                "model": model,
                "messages": messages,
                "stream": True,
                "stream_options": {"include_usage": True},
            },
            ensure_ascii=False,
            indent=2,
        )
    )

    stream = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.9,
        top_p=1.0,
        stream=True,
        stream_options={"include_usage": True},
    )

    print("\n=== Chunk parse (delta.content) ===")
    full_text: list[str] = []
    usage = None
    finish_reason = None

    for chunk in stream:
        # Final usage-only chunk may have empty choices.
        if chunk.usage:
            usage = chunk.usage
        if not chunk.choices:
            continue
        choice = chunk.choices[0]
        delta = choice.delta
        if choice.finish_reason:
            finish_reason = choice.finish_reason
        if delta.role:
            print(f"[role] {delta.role}")
        reasoning = getattr(delta, "reasoning_content", None)
        if reasoning:
            print(f"[reasoning] {reasoning}", end="", flush=True)
        if delta.content:
            full_text.append(delta.content)
            print(delta.content, end="", flush=True)

    print("\n\n=== Aggregated ===")
    print("finish_reason:", finish_reason)
    print("content:", "".join(full_text))
    print("usage:", usage)


if __name__ == "__main__":
    main()
