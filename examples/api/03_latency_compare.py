"""Compare non-streaming latency with streaming time to first output.

Run from the repository root:
    python examples/api/03_latency_compare.py
"""

from __future__ import annotations

import argparse
import time
from dataclasses import asdict, dataclass
from typing import Any, Callable

from common import (
    Hy3Config,
    StreamAccumulator,
    create_client,
    print_json,
    reasoning_extra_body,
)


@dataclass(frozen=True)
class NonStreamingTiming:
    total_seconds: float


@dataclass(frozen=True)
class StreamingTiming:
    first_output_seconds: float | None
    first_content_seconds: float | None
    total_seconds: float


def build_request(config: Hy3Config) -> dict[str, Any]:
    return {
        "model": config.model,
        "messages": [{"role": "user", "content": "请用三句话解释 API 幂等性。"}],
        "temperature": 0.9,
        "top_p": 1.0,
        "max_tokens": 256,
        "extra_body": reasoning_extra_body(config, enabled=False),
    }


def measure_non_streaming(
    client: Any, request: dict[str, Any], clock: Callable[[], float] = time.perf_counter
) -> NonStreamingTiming:
    started = clock()
    client.chat.completions.create(**request)
    return NonStreamingTiming(total_seconds=clock() - started)


def measure_streaming(
    client: Any, request: dict[str, Any], clock: Callable[[], float] = time.perf_counter
) -> StreamingTiming:
    streaming_request = {
        **request,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    started = clock()
    chunks = client.chat.completions.create(**streaming_request)
    accumulator = StreamAccumulator()
    first_output: float | None = None
    first_content: float | None = None

    for chunk in chunks:
        update = accumulator.add_chunk(chunk)
        now = clock()
        if first_output is None and (update.reasoning_content or update.content):
            first_output = now - started
        if first_content is None and update.content:
            first_content = now - started

    return StreamingTiming(
        first_output_seconds=first_output,
        first_content_seconds=first_content,
        total_seconds=clock() - started,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--warmup",
        action="store_true",
        help="Send one unmeasured request before comparing latency.",
    )
    args = parser.parse_args()

    config = Hy3Config.from_env()
    client = create_client(config)
    request = build_request(config)
    print_json("Shared request", request)

    if args.warmup:
        client.chat.completions.create(**request)

    non_streaming = measure_non_streaming(client, request)
    streaming = measure_streaming(client, request)
    print_json(
        "Latency comparison",
        {
            "non_streaming": asdict(non_streaming),
            "streaming": asdict(streaming),
            "note": "Each mode generates a separate answer; compare several runs.",
        },
    )


if __name__ == "__main__":
    main()
