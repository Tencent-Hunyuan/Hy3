"""Prompt builders that constrain Hy3 to the deterministic data context."""

from __future__ import annotations

import json
from typing import Any

SYSTEM_PROMPT = """You are Hy3, analyzing trusted Chinese population statistics.
Use only the supplied facts and calculations. Do not invent, interpolate, or forecast values.
Distinguish direct observations from interpretations. Mention missing years and source caveats.
Return a JSON object with keys: summary (string), key_findings (array of strings),
caveats (array of strings). Keep numeric claims tied to supplied values."""


def _context_text(context: dict[str, Any]) -> str:
    return json.dumps(context, ensure_ascii=False, indent=2, default=str)


def build_comparison_messages(
    context: dict[str, Any],
    focus: str | None = None,
) -> list[dict[str, str]]:
    """Build messages for cross-region comparison."""

    user_prompt = (
        "Compare the requested regions using the supplied rankings and differences. "
        "Explain the main contrasts and avoid causal claims unsupported by these data."
    )
    if focus:
        user_prompt += f" User focus: {focus}"
    user_prompt += f"\nTrusted data context:\n{_context_text(context)}"
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]


def build_trend_messages(
    context: dict[str, Any],
    question: str | None = None,
) -> list[dict[str, str]]:
    """Build messages for a single-region trend analysis."""

    user_prompt = (
        "Describe the trend, important changes, and practical interpretation using the "
        "supplied deterministic statistics. Do not create a prediction."
    )
    if question:
        user_prompt += f" User question: {question}"
    user_prompt += f"\nTrusted data context:\n{_context_text(context)}"
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]
