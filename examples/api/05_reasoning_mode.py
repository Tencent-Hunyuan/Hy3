"""Compare Hy3 direct-answer and deep-reasoning modes."""

from __future__ import annotations

import time
from typing import Any

from _client import (
    extra_field,
    get_client,
    model_name,
    reasoning_options,
)

PROMPT = "一个水池有两个进水管，单开分别 3 小时和 6 小时注满，同时开启多久注满？"


def run_mode(enabled: bool) -> dict[str, Any]:
    client = get_client()
    started = time.perf_counter()
    response = client.chat.completions.create(
        model=model_name(),
        messages=[{"role": "user", "content": PROMPT}],
        temperature=0.9,
        top_p=1.0,
        max_tokens=1024,
        extra_body=reasoning_options(enabled, effort="high"),
    )
    elapsed = time.perf_counter() - started
    message = response.choices[0].message
    reasoning = extra_field(message, "reasoning_content") or ""
    return {
        "mode": "enabled/high" if enabled else "disabled/no_think",
        "elapsed": elapsed,
        "answer": message.content or "",
        "reasoning": reasoning,
        "finish_reason": response.choices[0].finish_reason,
        "usage": response.usage,
    }


def main() -> None:
    for enabled in (False, True):
        result = run_mode(enabled)
        usage = result["usage"]
        print(f"=== {result['mode']} ===")
        print(f"elapsed: {result['elapsed']:.3f}s")
        print(f"reasoning characters: {len(result['reasoning'])}")
        if result["reasoning"]:
            print(f"reasoning preview: {result['reasoning'][:200]}")
        print(f"answer: {result['answer']}")
        print(f"finish_reason: {result['finish_reason']}")
        if usage:
            print(
                "usage: "
                f"prompt={usage.prompt_tokens}, "
                f"completion={usage.completion_tokens}, "
                f"total={usage.total_tokens}"
            )
        print()


if __name__ == "__main__":
    main()
