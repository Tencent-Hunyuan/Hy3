"""Shared configuration and response parsing for the Hy3 API examples."""

from __future__ import annotations

import copy
import json
import os
from dataclasses import asdict, dataclass, is_dataclass
from typing import Any

from openai import OpenAI

TOKENHUB_BASE_URL = "https://tokenhub.tencentmaas.com/v1"
VALID_API_STYLES = {"tokenhub", "self_hosted"}


def value(obj: Any, name: str, default: Any = None) -> Any:
    """Read a field from an SDK object or a plain mapping."""
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def to_plain(obj: Any) -> Any:
    """Convert OpenAI SDK models and dataclasses into JSON-serializable values."""
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, dict):
        return {key: to_plain(item) for key, item in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_plain(item) for item in obj]
    if hasattr(obj, "model_dump"):
        return to_plain(obj.model_dump(exclude_none=True))
    if is_dataclass(obj):
        return to_plain(asdict(obj))
    return str(obj)


@dataclass(frozen=True)
class Hy3Config:
    """Validated endpoint configuration loaded from environment variables."""

    base_url: str
    api_key: str
    model: str
    api_style: str
    timeout: float

    @classmethod
    def from_env(cls, source: dict[str, str] | None = None) -> "Hy3Config":
        env = os.environ if source is None else source
        base_url = env.get("HY3_BASE_URL", TOKENHUB_BASE_URL).rstrip("/")
        inferred_style = "tokenhub" if "tencentmaas.com" in base_url else "self_hosted"
        api_style = env.get("HY3_API_STYLE", inferred_style).strip().lower()
        if api_style not in VALID_API_STYLES:
            choices = ", ".join(sorted(VALID_API_STYLES))
            raise ValueError(f"HY3_API_STYLE must be one of: {choices}")

        api_key = env.get("HY3_API_KEY", "").strip()
        if not api_key:
            if api_style == "self_hosted":
                api_key = "EMPTY"
            else:
                raise ValueError(
                    "HY3_API_KEY is required. Create a TokenHub API key and "
                    "export it before running an example."
                )

        model = env.get("HY3_MODEL", "hy3").strip()
        if not model:
            raise ValueError("HY3_MODEL must not be empty")

        try:
            timeout = float(env.get("HY3_TIMEOUT", "120"))
        except ValueError as exc:
            raise ValueError("HY3_TIMEOUT must be a number of seconds") from exc
        if timeout <= 0:
            raise ValueError("HY3_TIMEOUT must be greater than zero")

        return cls(
            base_url=base_url,
            api_key=api_key,
            model=model,
            api_style=api_style,
            timeout=timeout,
        )


def create_client(config: Hy3Config, *, max_retries: int = 2) -> OpenAI:
    """Create an OpenAI-compatible client without logging credentials."""
    return OpenAI(
        base_url=config.base_url,
        api_key=config.api_key,
        timeout=config.timeout,
        max_retries=max_retries,
    )


def reasoning_extra_body(
    config: Hy3Config, *, enabled: bool, effort: str = "high"
) -> dict[str, Any]:
    """Map one reasoning choice to TokenHub or a self-hosted Hy3 server."""
    if effort not in {"low", "medium", "high"}:
        raise ValueError("effort must be low, medium, or high")

    if config.api_style == "tokenhub":
        body: dict[str, Any] = {
            "thinking": {"type": "enabled" if enabled else "disabled"}
        }
        if enabled:
            body["reasoning_effort"] = effort
        return body

    if enabled and effort == "medium":
        raise ValueError(
            "Self-hosted Hy3 supports reasoning_effort low or high, not medium"
        )
    self_hosted_effort = effort if enabled else "no_think"
    return {"chat_template_kwargs": {"reasoning_effort": self_hosted_effort}}


def completion_summary(completion: Any) -> dict[str, Any]:
    """Normalize the first choice of a non-streaming completion."""
    choices = value(completion, "choices", [])
    if not choices:
        raise ValueError("The completion did not contain any choices")
    choice = choices[0]
    message = value(choice, "message")
    if message is None:
        raise ValueError("The first completion choice did not contain a message")
    return {
        "id": value(completion, "id"),
        "model": value(completion, "model"),
        "content": value(message, "content"),
        "reasoning_content": value(message, "reasoning_content"),
        "tool_calls": to_plain(value(message, "tool_calls", [])),
        "finish_reason": value(choice, "finish_reason"),
        "usage": to_plain(value(completion, "usage")),
    }


def assistant_message_dict(message: Any) -> dict[str, Any]:
    """Preserve content, reasoning, and tool calls for the next API turn."""
    result = to_plain(message)
    if not isinstance(result, dict):
        raise TypeError("Assistant message could not be converted to a mapping")
    allowed = {"role", "content", "reasoning_content", "tool_calls"}
    result = {key: item for key, item in result.items() if key in allowed}
    result.setdefault("role", "assistant")
    return result


@dataclass(frozen=True)
class StreamUpdate:
    content: str = ""
    reasoning_content: str = ""


class StreamAccumulator:
    """Accumulate text, reasoning, usage, and fragmented streaming tool calls."""

    def __init__(self) -> None:
        self._content: list[str] = []
        self._reasoning: list[str] = []
        self._finish_reason: str | None = None
        self._usage: Any = None
        self._tool_calls: dict[int, dict[str, Any]] = {}

    def add_chunk(self, chunk: Any) -> StreamUpdate:
        usage = value(chunk, "usage")
        if usage is not None:
            self._usage = to_plain(usage)

        choices = value(chunk, "choices", [])
        if not choices:
            return StreamUpdate()

        choice = choices[0]
        finish_reason = value(choice, "finish_reason")
        if finish_reason is not None:
            self._finish_reason = finish_reason

        delta = value(choice, "delta")
        if delta is None:
            return StreamUpdate()

        content = value(delta, "content") or ""
        reasoning = value(delta, "reasoning_content") or ""
        if content:
            self._content.append(content)
        if reasoning:
            self._reasoning.append(reasoning)

        for call in value(delta, "tool_calls", []) or []:
            index = int(value(call, "index", 0))
            current = self._tool_calls.setdefault(
                index,
                {
                    "id": "",
                    "type": "function",
                    "function": {"name": "", "arguments": ""},
                },
            )
            call_id = value(call, "id")
            if call_id:
                current["id"] += call_id
            call_type = value(call, "type")
            if call_type:
                current["type"] = call_type
            function = value(call, "function")
            if function is not None:
                name = value(function, "name")
                arguments = value(function, "arguments")
                if name:
                    current["function"]["name"] += name
                if arguments:
                    current["function"]["arguments"] += arguments

        return StreamUpdate(content=content, reasoning_content=reasoning)

    def result(self) -> dict[str, Any]:
        return {
            "content": "".join(self._content),
            "reasoning_content": "".join(self._reasoning),
            "finish_reason": self._finish_reason,
            "usage": copy.deepcopy(self._usage),
            "tool_calls": [
                copy.deepcopy(self._tool_calls[index])
                for index in sorted(self._tool_calls)
            ],
        }


def print_json(label: str, payload: Any) -> None:
    """Print an inspectable request or normalized response."""
    print(f"\n{label}:")
    print(json.dumps(to_plain(payload), ensure_ascii=False, indent=2))
