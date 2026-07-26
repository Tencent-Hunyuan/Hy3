"""Compare non-streaming total latency with streaming TTFT and total latency."""

from __future__ import annotations

import argparse
import statistics
import time
from dataclasses import dataclass

from _client import get_client, model_name

PROMPT = "用不超过 120 字解释 HTTP keep-alive。"


@dataclass
class Measurement:
    mode: str
    ttft: float | None
    total: float
    characters: int


def measure_non_streaming() -> Measurement:
    client = get_client()
    start = time.perf_counter()
    response = client.chat.completions.create(
        model=model_name(),
        messages=[{"role": "user", "content": PROMPT}],
        temperature=0.9,
        top_p=1.0,
        max_tokens=256,
    )
    total = time.perf_counter() - start
    content = response.choices[0].message.content or ""
    return Measurement("non-streaming", None, total, len(content))


def measure_streaming() -> Measurement:
    client = get_client()
    start = time.perf_counter()
    first_token_at = None
    content_parts: list[str] = []

    stream = client.chat.completions.create(
        model=model_name(),
        messages=[{"role": "user", "content": PROMPT}],
        temperature=0.9,
        top_p=1.0,
        max_tokens=256,
        stream=True,
    )
    for chunk in stream:
        if not chunk.choices:
            continue
        text = chunk.choices[0].delta.content or ""
        if text:
            if first_token_at is None:
                first_token_at = time.perf_counter()
            content_parts.append(text)

    finished_at = time.perf_counter()
    return Measurement(
        "streaming",
        None if first_token_at is None else first_token_at - start,
        finished_at - start,
        len("".join(content_parts)),
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compare Hy3 streaming and non-streaming latency."
    )
    parser.add_argument("--runs", type=int, default=3, help="runs per mode")
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be at least 1")

    results: list[Measurement] = []
    for run in range(1, args.runs + 1):
        print(f"run {run}/{args.runs}")
        results.append(measure_non_streaming())
        results.append(measure_streaming())

    print("\nmode           TTFT(s)  total(s)  chars")
    for item in results:
        ttft = "-" if item.ttft is None else f"{item.ttft:.3f}"
        print(f"{item.mode:<14} {ttft:>7}  {item.total:>8.3f}  {item.characters:>5}")

    non_streaming = [item.total for item in results if item.mode == "non-streaming"]
    streaming = [item for item in results if item.mode == "streaming"]
    ttfts = [item.ttft for item in streaming if item.ttft is not None]
    print("\naverages")
    print(f"non-streaming total: {statistics.fmean(non_streaming):.3f}s")
    if ttfts:
        print(f"streaming TTFT:      {statistics.fmean(ttfts):.3f}s")
    print(
        "streaming total:     "
        f"{statistics.fmean(item.total for item in streaming):.3f}s"
    )


if __name__ == "__main__":
    main()
