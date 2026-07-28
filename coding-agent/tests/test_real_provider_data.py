"""用真实抓样的 LLM 响应 JSON 验证 provider 的解析逻辑。

这些测试的数据来自 tests/data/llm_responses/ 下真实结构的样本，解析走的是
providers 里真实的 chat / chat_stream 代码（只把 _client 换成返回真实样本的替身）。
"""
from __future__ import annotations

from providers.openai_provider import OpenAIProvider

from tests.real_helpers import fake_openai_client, load_llm_json


def _provider_with(payload, *, stream=False):
    p = OpenAIProvider(base_url="http://fake", api_key="k", model="hy3-pro")
    p._client = fake_openai_client(chunks=payload) if stream else fake_openai_client(completion=payload)
    return p


def test_provider_parses_real_chat_response():
    payload = load_llm_json("chat_response.json")
    out = _provider_with(payload).chat(
        messages=[{"role": "user", "content": "hi"}],
        tools=[{"type": "function", "function": {"name": "read_file"}}],
    )
    assert out.content == "我来帮你读取 main.py 看看斐波那契的实现。"
    assert out.reasoning_content == "用户想了解实现，我应该先读源码再总结，而不是直接猜测。"
    assert len(out.tool_calls) == 1
    tc = out.tool_calls[0]
    assert tc.id == "call_abc123"
    assert tc.name == "read_file"
    assert tc.arguments == {"path": "main.py"}


def test_provider_falls_back_on_bad_json_args():
    payload = load_llm_json("chat_response_bad_args.json")
    out = _provider_with(payload).chat(messages=[{"role": "user", "content": "hi"}])
    # 真实模型偶尔会吐出非法 JSON 的 arguments，解析应回退为 {}
    assert out.tool_calls[0].name == "glob_files"
    assert out.tool_calls[0].arguments == {}


def test_provider_parses_real_stream_chunks():
    payload = load_llm_json("stream_chunks.json")
    events = list(_provider_with(payload, stream=True).chat_stream(
        messages=[{"role": "user", "content": "hi"}]
    ))

    reasoning = [e["content"] for e in events if e["type"] == "reasoning"]
    tokens = [e["content"] for e in events if e["type"] == "token"]
    assert reasoning == ["让我先分析需求。", "需要读取源码。"]
    assert tokens == ["开始", "执行工具。"]

    done = [e for e in events if e["type"] == "done"]
    assert done, "应以 done 事件结束"
    tcs = done[0]["result"].tool_calls
    assert tcs[0].name == "read_file"
    assert tcs[0].arguments == {"path": "main.py"}
