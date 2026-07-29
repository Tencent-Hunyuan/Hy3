"""Hy3 basic chat example: one-turn and multi-turn conversations."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

try:
    from api.examples.common import Hy3Settings, create_client
except ModuleNotFoundError:
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from api.examples.common import Hy3Settings, create_client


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


def run_single_turn(
    client: Any,
    settings: Hy3Settings,
    *,
    prompt: str,
) -> dict[str, Any]:
    """Send one user message and parse the complete response."""

    response = client.chat.completions.create(
        model=settings.model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.9,
        top_p=1.0,
        max_tokens=2048,
    )
    choice = response.choices[0]
    return {
        "content": choice.message.content,
        "finish_reason": choice.finish_reason,
        "usage": _usage_to_dict(response.usage),
    }


def run_multi_turn(
    client: Any,
    settings: Hy3Settings,
    *,
    first_prompt: str,
    follow_up: str,
) -> dict[str, Any]:
    """Run two turns while explicitly preserving conversation history."""

    messages = [{"role": "user", "content": first_prompt}]
    first = client.chat.completions.create(
        model=settings.model,
        messages=messages,
        temperature=0.9,
        top_p=1.0,
        max_tokens=2048,
    )
    first_reply = first.choices[0].message.content
    messages.append({"role": "assistant", "content": first_reply})
    messages.append({"role": "user", "content": follow_up})

    second = client.chat.completions.create(
        model=settings.model,
        messages=messages,
        temperature=0.9,
        top_p=1.0,
        max_tokens=2048,
    )
    return {
        "first_reply": first_reply,
        "second_reply": second.choices[0].message.content,
        "usage": _usage_to_dict(second.usage),
    }


def main() -> None:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    settings = Hy3Settings.from_env()
    client = create_client(settings)

    single = run_single_turn(
        client,
        settings,
        prompt="用一句话解释什么是量子计算。",
    )
    print("=== Single turn ===")
    print(json.dumps(single, ensure_ascii=False, indent=2))

    multi = run_multi_turn(
        client,
        settings,
        first_prompt="推荐一本科幻小说。",
        follow_up="我喜欢《三体》，再推荐一本风格相近的作品。",
    )
    print("\n=== Multi-turn ===")
    print(json.dumps(multi, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
