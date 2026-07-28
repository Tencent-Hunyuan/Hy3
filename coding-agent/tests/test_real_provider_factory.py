"""真实 Provider 工厂：按名称创建正确实现，未知名称回退 openai。"""
from providers import create_provider
from providers.openai_provider import OpenAIProvider
from providers.anthropic_provider import AnthropicProvider


def test_create_openai():
    p = create_provider("openai", base_url="http://x", api_key="k", model="m")
    assert isinstance(p, OpenAIProvider)
    assert p.model == "m"


def test_create_anthropic():
    p = create_provider("anthropic", base_url="http://x", api_key="k", model="m")
    assert isinstance(p, AnthropicProvider)


def test_unknown_name_falls_back_to_openai():
    p = create_provider("unknown-backend", base_url="http://x", api_key="k", model="m")
    assert isinstance(p, OpenAIProvider)


def test_reasoning_effort_passed_through():
    p = create_provider(
        "openai", base_url="x", api_key="k", model="m", reasoning_effort="high"
    )
    assert getattr(p, "reasoning_effort", None) == "high"
