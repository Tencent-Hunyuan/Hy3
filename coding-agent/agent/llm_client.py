"""OpenAI 兼容的 LLM 客户端封装：统一云端 API 与本地 Hy3/vLLM 端点。

LLMClient 是一个薄封装：按 provider 名称委托给 providers 包中的具体实现，
自身保持与引擎一致的 chat / chat_stream 接口，便于切换模型后端。
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass
class ChatResult:
    content: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    reasoning_content: str = ""


class LLMClient:
    """封装 LLM 调用，按 provider 委托给具体实现。

    - 切换本地模型/其他 OpenAI 兼容端点：改 base_url。
    - 切换 Anthropic：provider="anthropic"（OpenAI 兼容端点接入）。
    - Hy3 特有的 reasoning_effort 通过 extra_body 透传。
    """

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        reasoning_effort: str | None = None,
        provider: str = "openai",
    ) -> None:
        from providers import create_provider

        self.model = model
        self.provider = create_provider(
            provider,
            base_url=base_url,
            api_key=api_key,
            model=model,
            reasoning_effort=reasoning_effort,
        )

    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> ChatResult:
        return self.provider.chat(messages=messages, tools=tools)

    def chat_stream(self, messages: list[dict], tools: list[dict] | None = None):
        yield from self.provider.chat_stream(messages=messages, tools=tools)
