"""真实数据驱动：AnthropicProvider 默认配置，并用真实 LLM 响应样本验证
其继承 OpenAIProvider 的解析逻辑（含流式增量组装）。"""
from __future__ import annotations

from providers.anthropic_provider import AnthropicProvider

from tests.real_helpers import fake_openai_client, load_llm_json


def test_anthropic_default_model_and_endpoint():
    p = AnthropicProvider(api_key="secret")
    assert p.model == "claude-sonnet-4-20250514"
    # 默认端点（构造 OpenAI 客户端时不报错即代表端点合法）
    assert p._client is not None


def test_anthropic_parses_real_chat_response():
    payload = load_llm_json("chat_response.json")
    p = AnthropicProvider(api_key="secret")
    p._client = fake_openai_client(completion=payload)
    out = p.chat(messages=[{"role": "user", "content": "hi"}])
    assert out.content == "我来帮你读取 main.py 看看斐波那契的实现。"
    assert out.tool_calls[0].name == "read_file"
    assert out.tool_calls[0].arguments == {"path": "main.py"}


def test_anthropic_parses_real_stream_chunks():
    payload = load_llm_json("stream_chunks.json")
    p = AnthropicProvider(api_key="secret")
    p._client = fake_openai_client(chunks=payload)
    events = list(p.chat_stream(messages=[{"role": "user", "content": "hi"}]))
    tokens = [e["content"] for e in events if e["type"] == "token"]
    assert tokens == ["开始", "执行工具。"]
    done = [e for e in events if e["type"] == "done"][0]
    assert done["result"].tool_calls[0].name == "read_file"
