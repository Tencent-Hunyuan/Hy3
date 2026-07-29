"""Compare non-streaming total latency with streaming TTFT."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Callable

try:
    from api.examples.common import Hy3Settings, create_client, usage_to_dict
except ModuleNotFoundError:
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from api.examples.common import Hy3Settings, create_client, usage_to_dict


def compare_latency(
    client: Any,
    settings: Hy3Settings,
    *,
    prompt: str,
    clock: Callable[[], float] = time.perf_counter,
) -> dict[str, Any]:
    """Measure one non-streaming and one streaming request."""

    messages = [{"role": "user", "content": prompt}]

    non_streaming_start = clock()
    non_streaming_response = client.chat.completions.create(
        model=settings.model,
        messages=messages,
        stream=False,
        temperature=0.9,
        top_p=1.0,
        max_tokens=2048,
    )
    non_streaming_total = clock() - non_streaming_start

    streaming_start = clock()
    stream = client.chat.completions.create(
        model=settings.model,
        messages=messages,
        stream=True,
        temperature=0.9,
        top_p=1.0,
        max_tokens=2048,
    )
    first_token_at: float | None = None
    content_parts: list[str] = []
    streaming_finish_reason: str | None = None
    streaming_usage: dict[str, int] | None = None
    for chunk in stream:
        if getattr(chunk, "usage", None) is not None:
            streaming_usage = usage_to_dict(chunk.usage)
        if not getattr(chunk, "choices", None):
            continue
        choice = chunk.choices[0]
        content = getattr(choice.delta, "content", None)
        if content:
            if first_token_at is None:
                first_token_at = clock()
            content_parts.append(content)
        if choice.finish_reason:
            streaming_finish_reason = choice.finish_reason
    streaming_total = clock() - streaming_start

    return {
        "non_streaming": {
            "total_seconds": non_streaming_total,
            "content": non_streaming_response.choices[0].message.content,
            "finish_reason": non_streaming_response.choices[0].finish_reason,
            "usage": usage_to_dict(non_streaming_response.usage),
        },
        "streaming": {
            "ttft_seconds": (
                first_token_at - streaming_start
                if first_token_at is not None
                else None
            ),
            "total_seconds": streaming_total,
            "content": "".join(content_parts),
            "finish_reason": streaming_finish_reason,
            "usage": streaming_usage,
        },
    }


def main() -> None:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    settings = Hy3Settings.from_env()
    client = create_client(settings)
    result = compare_latency(
        client,
        settings,
        prompt="解释 Transformer 的自注意力机制。",
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print(
        "\n提示：这是两次独立请求的单次采样，"
        "网络、排队和生成长度都会影响结果。"
    )


if __name__ == "__main__":
    main()
