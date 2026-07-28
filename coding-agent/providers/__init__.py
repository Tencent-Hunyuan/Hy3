"""Provider 工厂：按名称创建对应的 LLM provider。

支持：openai（默认，含任意 OpenAI 兼容端点）、anthropic（OpenAI 兼容接入）。
"""
from __future__ import annotations

from providers.anthropic_provider import AnthropicProvider
from providers.openai_provider import OpenAIProvider

_PROVIDERS = {
    "openai": OpenAIProvider,
    "anthropic": AnthropicProvider,
}


def create_provider(name: str, **kwargs):
    cls = _PROVIDERS.get(name, OpenAIProvider)
    return cls(**kwargs)
