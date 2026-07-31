#!/usr/bin/env python3
"""05 – Reasoning mode on/off comparison."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.client import get_client, get_model, print_message

QUESTION = "小明有 5 个苹果，给了小红 2 个，又买了 3 个，还剩几个？"


def is_local_server(base_url: str) -> bool:
    host = base_url.lower()
    return "127.0.0.1" in host or "localhost" in host


def call_with_effort(label: str, extra_body: dict) -> dict:
    client = get_client()
    model = get_model()
    messages = [{"role": "user", "content": QUESTION}]
    print(f"\n=== {label} ===")
    print(
        json.dumps(
            {"model": model, "messages": messages, "extra_body": extra_body},
            ensure_ascii=False,
            indent=2,
        )
    )
    t0 = time.perf_counter()
    resp = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.9,
        top_p=1.0,
        extra_body=extra_body,
    )
    elapsed = (time.perf_counter() - t0) * 1000
    msg = resp.choices[0].message
    reasoning = getattr(msg, "reasoning_content", None)
    print_message(msg)
    print("usage:", resp.usage)
    print(f"latency_ms: {elapsed:.2f}")
    return {
        "label": label,
        "has_reasoning": bool(reasoning),
        "reasoning_preview": (reasoning or "")[:120],
        "content": msg.content,
        "latency_ms": round(elapsed, 2),
        "usage": resp.usage.model_dump() if resp.usage else None,
    }


def main() -> None:
    base = os.environ.get("HY3_BASE_URL", "https://tokenhub.tencentmaas.com/v1")
    results = []

    if is_local_server(base):
        # Local vLLM / SGLang: chat_template_kwargs.reasoning_effort
        results.append(
            call_with_effort(
                "local / no_think (direct)",
                {"chat_template_kwargs": {"reasoning_effort": "no_think"}},
            )
        )
        results.append(
            call_with_effort(
                "local / high (deep think)",
                {"chat_template_kwargs": {"reasoning_effort": "high"}},
            )
        )
    else:
        # TokenHub: reasoning_effort or thinking.enabled
        results.append(
            call_with_effort(
                "TokenHub / default (low)",
                {},
            )
        )
        results.append(
            call_with_effort(
                "TokenHub / thinking enabled",
                {"thinking": {"type": "enabled"}},
            )
        )
        results.append(
            call_with_effort(
                "TokenHub / reasoning_effort=high",
                {"reasoning_effort": "high"},
            )
        )

    print("\n=== Comparison summary ===")
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
