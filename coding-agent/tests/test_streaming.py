from agent.llm_client import ChatResult, LLMClient
from agent.agent import AgentEngine


class FakeStreamClient:
    """直接产出 token 事件的假客户端（不依赖 openai）。"""

    def __init__(self, words):
        self.words = words

    def chat(self, messages, tools=None):
        return ChatResult(content=" ".join(self.words), tool_calls=[])

    def chat_stream(self, messages, tools=None):
        for w in self.words:
            yield {"type": "token", "content": w + " "}
        yield {"type": "done", "result": ChatResult(content=" ".join(self.words), tool_calls=[])}


def test_engine_stream_emits_tokens(tmp_path):
    eng = AgentEngine(FakeStreamClient(["hello", "world"]), workspace=tmp_path, max_iter=5)
    events = list(eng.run("hi", stream=True))
    tokens = [e for e in events if e["type"] == "token"]
    assert len(tokens) == 2
    assert "".join(e["content"] for e in tokens).strip() == "hello world"
    finals = [e for e in events if e["type"] == "final"]
    assert finals and finals[0]["content"] == "hello world"


# ---- 直接测试 chat_stream 对 tool_calls 增量的组装 ----


class _Delta:
    def __init__(self, content=None, tool_calls=None, reasoning_content=None):
        self.content = content
        self.tool_calls = tool_calls
        self.reasoning_content = reasoning_content


class _Choice:
    def __init__(self, delta):
        self.delta = delta


class _Chunk:
    def __init__(self, delta):
        self.choices = [_Choice(delta)]


class _Fn:
    def __init__(self, name=None, arguments=None):
        self.name = name
        self.arguments = arguments


class _TC:
    def __init__(self, index, id=None, name=None, arguments=None):
        self.index = index
        self.id = id
        self.function = _Fn(name, arguments)


class _Completer:
    def __init__(self, chunks):
        self._chunks = chunks

    def create(self, **kwargs):
        assert kwargs.get("stream") is True
        return iter(self._chunks)


def test_chat_stream_assembles_tool_calls():
    chunks = [
        _Chunk(_Delta(tool_calls=[_TC(0, id="call_1", name="fs_list", arguments="")])),
        _Chunk(_Delta(tool_calls=[_TC(0, arguments='{"path": "."}')])),
        _Chunk(_Delta(content="done")),
    ]
    client = LLMClient(base_url="x", api_key="y", model="m")
    client.provider._client = type("C", (), {"chat": type("M", (), {"completions": _Completer(chunks)})()})()

    events = list(client.chat_stream([{"role": "user", "content": "x"}]))
    done = [e for e in events if e["type"] == "done"][0]["result"]
    assert len(done.tool_calls) == 1
    tc = done.tool_calls[0]
    assert tc.name == "fs_list"
    assert tc.arguments == {"path": "."}
    assert "".join(e["content"] for e in events if e["type"] == "token") == "done"
