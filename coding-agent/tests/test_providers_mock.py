"""用 unittest.mock 替身 OpenAI SDK，验证 provider 的请求构建与响应解析（无网络）。"""
from unittest.mock import MagicMock, patch

from providers.openai_provider import OpenAIProvider


def _make_provider(**kwargs):
    with patch("providers.openai_provider.OpenAI") as MockOpenAI:
        provider = OpenAIProvider(
            base_url="http://fake", api_key="k", model="m", **kwargs
        )
        mock_client = MockOpenAI.return_value
    return provider, mock_client


# ---------- chat() ----------


def test_chat_builds_request_and_parses_content():
    provider, mock_client = _make_provider(reasoning_effort="low")

    msg = MagicMock()
    msg.content = "hello"
    msg.tool_calls = None
    msg.reasoning_content = "thinking"
    resp = MagicMock()
    resp.choices = [MagicMock(message=msg)]
    mock_client.chat.completions.create.return_value = resp

    result = provider.chat(
        messages=[{"role": "user", "content": "hi"}],
        tools=[{"type": "function", "function": {}}],
    )

    kwargs = mock_client.chat.completions.create.call_args.kwargs
    assert kwargs["model"] == "m"
    assert kwargs["tools"] == [{"type": "function", "function": {}}]
    assert kwargs["tool_choice"] == "auto"
    assert kwargs["extra_body"]["chat_template_kwargs"]["reasoning_effort"] == "low"
    # 没有 tools 时不应发送 tools，但 reasoning_effort 仍应透传 extra_body
    provider.chat([{"role": "user", "content": "x"}])
    kwargs2 = mock_client.chat.completions.create.call_args.kwargs
    assert "tools" not in kwargs2
    assert kwargs2["extra_body"]["chat_template_kwargs"]["reasoning_effort"] == "low"

    assert result.content == "hello"
    assert result.reasoning_content == "thinking"
    assert result.tool_calls == []


def test_chat_parses_tool_calls():
    provider, mock_client = _make_provider()

    tc = MagicMock()
    tc.id = "call_1"
    tc.function.name = "fs_list"
    tc.function.arguments = '{"path": "."}'
    msg = MagicMock()
    msg.content = ""
    msg.tool_calls = [tc]
    msg.reasoning_content = ""
    resp = MagicMock()
    resp.choices = [MagicMock(message=msg)]
    mock_client.chat.completions.create.return_value = resp

    result = provider.chat(messages=[], tools=[])
    assert len(result.tool_calls) == 1
    t = result.tool_calls[0]
    assert t.id == "call_1"
    assert t.name == "fs_list"
    assert t.arguments == {"path": "."}


def test_chat_handles_malformed_arguments():
    provider, mock_client = _make_provider()

    tc = MagicMock()
    tc.id = "c"
    tc.function.name = "x"
    tc.function.arguments = "not json"
    msg = MagicMock()
    msg.content = ""
    msg.tool_calls = [tc]
    msg.reasoning_content = ""
    resp = MagicMock()
    resp.choices = [MagicMock(message=msg)]
    mock_client.chat.completions.create.return_value = resp

    result = provider.chat(messages=[], tools=[])
    assert result.tool_calls[0].arguments == {}


# ---------- chat_stream() ----------


class _Fn:
    def __init__(self, name=None, arguments=None):
        self.name = name
        self.arguments = arguments


class _TC:
    def __init__(self, index, id=None, name=None, arguments=None):
        self.index = index
        self.id = id
        self.function = _Fn(name, arguments)


class _Delta:
    def __init__(self, content=None, reasoning_content=None, tool_calls=None):
        self.content = content
        self.reasoning_content = reasoning_content
        self.tool_calls = tool_calls


class _Chunk:
    def __init__(self, delta):
        self.choices = [MagicMock(delta=delta)]


def test_chat_stream_yields_tokens_reasoning_and_done():
    provider, mock_client = _make_provider()

    chunks = [
        _Chunk(_Delta(reasoning_content="think")),
        _Chunk(_Delta(content="hel")),
        _Chunk(_Delta(content="lo")),
    ]
    mock_client.chat.completions.create.return_value = iter(chunks)

    events = list(provider.chat_stream(messages=[], tools=[]))

    kwargs = mock_client.chat.completions.create.call_args.kwargs
    assert kwargs["stream"] is True

    types = [e["type"] for e in events]
    assert types[0] == "reasoning"
    assert types[1] == "token"
    assert types[2] == "token"
    assert events[-1]["type"] == "done"
    assert "".join(e["content"] for e in events if e["type"] == "token") == "hello"
    assert events[-1]["result"].reasoning_content == "think"


def test_chat_stream_assembles_tool_calls_and_skips_empty_chunks():
    provider, mock_client = _make_provider()

    chunks = [
        _Chunk(_Delta(tool_calls=[_TC(0, id="c1", name="fs_list", arguments="")])),
        _Chunk(_Delta()),  # 空 chunk，应被忽略
        _Chunk(_Delta(tool_calls=[_TC(0, arguments='{"path": "."}')])),
        _Chunk(_Delta(content="done")),
    ]
    mock_client.chat.completions.create.return_value = iter(chunks)

    events = list(provider.chat_stream(messages=[], tools=[{"type": "function"}]))
    done = [e for e in events if e["type"] == "done"][0]["result"]

    assert len(done.tool_calls) == 1
    t = done.tool_calls[0]
    assert t.name == "fs_list"
    assert t.arguments == {"path": "."}
    assert "".join(e["content"] for e in events if e["type"] == "token") == "done"


def test_anthropic_provider_default_model_and_endpoint():
    from providers.anthropic_provider import AnthropicProvider

    with patch("providers.openai_provider.OpenAI") as MockOpenAI:
        provider = AnthropicProvider(api_key="sk", model="claude-opus-4")
        assert provider.model == "claude-opus-4"
        MockOpenAI.assert_called_once()
        call_kwargs = MockOpenAI.call_args.kwargs
        assert call_kwargs["base_url"].startswith("https://api.anthropic.com")
        assert call_kwargs["api_key"] == "sk"
