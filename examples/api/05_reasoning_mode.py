"""Compare Hy3 direct-response and deep-reasoning modes.

Run from the repository root:
    python examples/api/05_reasoning_mode.py
"""

from __future__ import annotations

import time
from typing import Any

from common import (
    Hy3Config,
    completion_summary,
    create_client,
    print_json,
    reasoning_extra_body,
)

QUESTION = "若所有 A 都是 B，且没有 B 是 C，能否推出没有 A 是 C？请说明理由。"


def run_mode(
    client: Any, config: Hy3Config, *, enabled: bool, effort: str = "high"
) -> dict[str, Any]:
    request = {
        "model": config.model,
        "messages": [{"role": "user", "content": QUESTION}],
        "temperature": 0.9,
        "top_p": 1.0,
        "max_tokens": 1024,
        "extra_body": reasoning_extra_body(config, enabled=enabled, effort=effort),
    }
    label = "deep reasoning" if enabled else "direct response"
    print_json(f"{label.title()} request", request)
    started = time.perf_counter()
    result = completion_summary(client.chat.completions.create(**request))
    result["elapsed_seconds"] = time.perf_counter() - started
    print_json(f"{label.title()} response", result)
    return result


def main() -> None:
    config = Hy3Config.from_env()
    client = create_client(config)
    direct = run_mode(client, config, enabled=False)
    deep = run_mode(client, config, enabled=True, effort="high")
    print_json(
        "Comparison",
        {
            "direct": {
                "elapsed_seconds": direct["elapsed_seconds"],
                "usage": direct["usage"],
            },
            "deep": {
                "elapsed_seconds": deep["elapsed_seconds"],
                "usage": deep["usage"],
                "reasoning_returned_separately": bool(deep["reasoning_content"]),
            },
        },
    )


if __name__ == "__main__":
    main()
