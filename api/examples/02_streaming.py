"""Hy3 streaming example with safe chunk parsing."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

try:
    from api.examples.common import (
        Hy3Settings,
        create_client,
        reasoning_extra_body,
    )
except ModuleNotFoundError:
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from api.examples.common import (
        Hy3Settings,
        create_client,
        reasoning_extra_body,
    )


def _usage_to_dict(usage: Any) -> dict[str, int] | None:
    if usage is None:
        return None
    if hasattr(usage, "model_dump"):
        return usage.model_dump()
    return {
        key: getattr(usage, key)
        for key in ("prompt_tokens", "completion_tokens", "total_tokens")
        if hasattr(usage, key)
    }


def consume_stream(
    chunks: Iterable[Any],
    *,
    print_chunks: bool = True,
) -> dict[str, Any]:
    """Aggregate content, reasoning, finish reason, and usage from SSE chunks."""

    content_parts: list[str] = []
    reasoning_parts: list[str] = []
    finish_reason: str | None = None
    usage: dict[str, int] | None = None
    chunk_count = 0

    for chunk in chunks:
        chunk_count += 1
        if getattr(chunk, "usage", None) is not None:
            usage = _usage_to_dict(chunk.usage)
        if not getattr(chunk, "choices", None):
            continue

        choice = chunk.choices[0]
        delta = choice.delta
        reasoning = getattr(delta, "reasoning_content", None)
        content = getattr(delta, "content", None)
        if reasoning:
            reasoning_parts.append(reasoning)
            if print_chunks:
                print(reasoning, end="", flush=True)
        if content:
            content_parts.append(content)
            if print_chunks:
                print(content, end="", flush=True)
        if choice.finish_reason:
            finish_reason = choice.finish_reason

    if print_chunks:
        print()
    return {
        "reasoning_content": "".join(reasoning_parts),
        "content": "".join(content_parts),
        "finish_reason": finish_reason,
        "usage": usage,
        "chunk_count": chunk_count,
    }


def run_stream(
    client: Any,
    settings: Hy3Settings,
    *,
    prompt: str,
    print_chunks: bool = True,
) -> dict[str, Any]:
    """Create a streaming request and parse every returned chunk."""

    stream = client.chat.completions.create(
        model=settings.model,
        messages=[{"role": "user", "content": prompt}],
        stream=True,
        stream_options={"include_usage": True},
        temperature=0.9,
        top_p=1.0,
        max_tokens=2048,
        extra_body=reasoning_extra_body("no_think", settings.provider),
    )
    return consume_stream(stream, print_chunks=print_chunks)


def main() -> None:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    settings = Hy3Settings.from_env()
    client = create_client(settings)
    print("=== Streaming response ===")
    result = run_stream(
        client,
        settings,
        prompt="写一段关于人工智能未来的短文。",
    )
    print("\n=== Parsed response ===")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
