"""Compare Hy3 reasoning modes and parse reasoning separately from the answer."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

try:
    from api.examples.common import (
        Hy3Settings,
        create_client,
        reasoning_extra_body,
        usage_to_dict,
    )
except ModuleNotFoundError:
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from api.examples.common import (
        Hy3Settings,
        create_client,
        reasoning_extra_body,
        usage_to_dict,
    )


def run_reasoning_mode(
    client: Any,
    settings: Hy3Settings,
    *,
    prompt: str,
    effort: str,
) -> dict[str, Any]:
    """Run one reasoning mode and return reasoning and final answer separately."""

    response = client.chat.completions.create(
        model=settings.model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.9,
        top_p=1.0,
        max_tokens=16000,
        extra_body=reasoning_extra_body(effort, settings.provider),
    )
    choice = response.choices[0]
    message = choice.message
    return {
        "effort": effort,
        "reasoning_content": getattr(message, "reasoning_content", None),
        "content": message.content,
        "finish_reason": choice.finish_reason,
        "usage": usage_to_dict(response.usage),
    }


def compare_reasoning_modes(
    client: Any,
    settings: Hy3Settings,
    *,
    prompt: str,
) -> list[dict[str, Any]]:
    """Run no_think, low, and high as independent requests."""

    return [
        run_reasoning_mode(
            client,
            settings,
            prompt=prompt,
            effort=effort,
        )
        for effort in ("no_think", "low", "high")
    ]


def main() -> None:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    settings = Hy3Settings.from_env()
    client = create_client(settings)
    results = compare_reasoning_modes(
        client,
        settings,
        prompt=(
            "一个水池单开进水管 3 小时注满，单开出水管 5 小时排空。"
            "同时打开需要多久注满？"
        ),
    )
    print(json.dumps(results, ensure_ascii=False, indent=2))
    print(
        "\n注意：思考过程与最终回答共享 max_tokens。"
        "复杂任务若出现空响应或截断，请优先增大 max_tokens。"
    )


if __name__ == "__main__":
    main()
