from __future__ import annotations

from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any


class FakeCompletions:
    def __init__(self, responses: list[Any]) -> None:
        self.responses = list(responses)
        self.calls: list[dict[str, Any]] = []

    def create(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        if not self.responses:
            raise AssertionError("FakeCompletions has no queued response")
        response = self.responses.pop(0)
        if isinstance(response, BaseException):
            raise response
        return response


class FakeClient:
    def __init__(self, responses: list[Any]) -> None:
        self.completions = FakeCompletions(responses)
        self.chat = SimpleNamespace(completions=self.completions)


@dataclass
class FakeToolFunction:
    name: str
    arguments: str


@dataclass
class FakeToolCall:
    id: str
    function: FakeToolFunction
    type: str = "function"


@dataclass
class FakeMessage:
    content: str | None = None
    reasoning_content: str | None = None
    tool_calls: list[FakeToolCall] = field(default_factory=list)
    role: str = "assistant"

    def model_dump(self, exclude_none: bool = False) -> dict[str, Any]:
        data: dict[str, Any] = {
            "role": self.role,
            "content": self.content,
            "reasoning_content": self.reasoning_content,
            "tool_calls": [
                {
                    "id": call.id,
                    "type": call.type,
                    "function": {
                        "name": call.function.name,
                        "arguments": call.function.arguments,
                    },
                }
                for call in self.tool_calls
            ],
        }
        if exclude_none:
            return {key: value for key, value in data.items() if value is not None}
        return data


def fake_response(
    content: str | None,
    *,
    reasoning_content: str | None = None,
    tool_calls: list[FakeToolCall] | None = None,
    finish_reason: str = "stop",
    usage: dict[str, int] | None = None,
) -> Any:
    message = FakeMessage(
        content=content,
        reasoning_content=reasoning_content,
        tool_calls=tool_calls or [],
    )
    choice = SimpleNamespace(message=message, finish_reason=finish_reason)
    usage_obj = SimpleNamespace(**usage) if usage is not None else None
    if usage_obj is not None:
        usage_obj.model_dump = lambda: usage.copy()
    return SimpleNamespace(choices=[choice], usage=usage_obj)


def fake_chunk(
    *,
    content: str | None = None,
    reasoning_content: str | None = None,
    finish_reason: str | None = None,
    usage: dict[str, int] | None = None,
    empty_choices: bool = False,
) -> Any:
    usage_obj = SimpleNamespace(**usage) if usage is not None else None
    if usage_obj is not None:
        usage_obj.model_dump = lambda: usage.copy()
    if empty_choices:
        return SimpleNamespace(choices=[], usage=usage_obj)
    delta = SimpleNamespace(
        content=content,
        reasoning_content=reasoning_content,
    )
    choice = SimpleNamespace(delta=delta, finish_reason=finish_reason)
    return SimpleNamespace(choices=[choice], usage=usage_obj)
