#!/usr/bin/env python3
"""03 – Non-streaming vs streaming: TTFT and total latency."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.client import get_client, get_model

PROMPT = "请用约 120 字介绍 Hy3 模型的架构特点。"


def run_non_stream() -> dict:
    client = get_client()
    model = get_model()
    t0 = time.perf_counter()
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": PROMPT}],
        temperature=0.9,
        top_p=1.0,
        stream=False,
        max_tokens=256,
    )
    total_ms = (time.perf_counter() - t0) * 1000
    text = response.choices[0].message.content or ""
    # Non-stream: first visible token ≈ full response arrival.
    return {
        "mode": "non-stream",
        "ttft_ms": round(total_ms, 2),
        "total_ms": round(total_ms, 2),
        "chars": len(text),
        "usage": response.usage.model_dump() if response.usage else None,
        "preview": text[:80].replace("\n", " "),
    }


def run_stream() -> dict:
    client = get_client()
    model = get_model()
    t0 = time.perf_counter()
    stream = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": PROMPT}],
        temperature=0.9,
        top_p=1.0,
        stream=True,
        stream_options={"include_usage": True},
        max_tokens=256,
    )
    ttft_ms = None
    parts: list[str] = []
    usage = None
    for chunk in stream:
        if chunk.usage:
            usage = chunk.usage
        if not chunk.choices:
            continue
        delta = chunk.choices[0].delta
        piece = delta.content or getattr(delta, "reasoning_content", None)
        if piece:
            if ttft_ms is None:
                ttft_ms = (time.perf_counter() - t0) * 1000
            if delta.content:
                parts.append(delta.content)
    total_ms = (time.perf_counter() - t0) * 1000
    text = "".join(parts)
    return {
        "mode": "stream",
        "ttft_ms": round(ttft_ms or total_ms, 2),
        "total_ms": round(total_ms, 2),
        "chars": len(text),
        "usage": usage.model_dump() if usage else None,
        "preview": text[:80].replace("\n", " "),
    }


def main() -> None:
    print("=== Shared prompt ===")
    print(PROMPT)
    print("\n=== Non-stream ===")
    non = run_non_stream()
    print(json.dumps(non, ensure_ascii=False, indent=2))
    print("\n=== Stream ===")
    st = run_stream()
    print(json.dumps(st, ensure_ascii=False, indent=2))
    print("\n=== Compare ===")
    print(
        f"TTFT  stream={st['ttft_ms']} ms  vs  non-stream≈{non['ttft_ms']} ms\n"
        f"Total stream={st['total_ms']} ms vs non-stream={non['total_ms']} ms"
    )


if __name__ == "__main__":
    main()
