"""agentic 主循环测试：最终答复、单次工具调用、最大步数保护。"""
from agent.agent import AgentEngine
from agent.llm_client import ChatResult, ToolCall


class FakeClient:
    def __init__(self, responses):
        self.responses = responses
        self.i = 0

    def chat(self, messages, tools=None):
        r = self.responses[self.i]
        self.i += 1
        return r


def test_final_answer():
    client = FakeClient([ChatResult(content="done", tool_calls=[])])
    eng = AgentEngine(client, workspace=".", max_iter=5)
    events = list(eng.run("hi", approve=lambda p: True))
    assert events[-1]["type"] == "final"
    assert events[-1]["content"] == "done"


def test_single_tool_call():
    tcs = [ToolCall(id="1", name="run_command", arguments={"command": "echo hi"})]
    client = FakeClient(
        [
            ChatResult(content="", tool_calls=tcs),
            ChatResult(content="finished", tool_calls=[]),
        ]
    )
    eng = AgentEngine(client, workspace=".", max_iter=5)
    events = list(eng.run("do it", approve=lambda p: True))
    types = [e["type"] for e in events]
    assert "tool_call" in types and "tool_result" in types
    assert events[-1]["type"] == "final"


def test_max_iter_stop():
    tcs = [ToolCall(id="x", name="run_command", arguments={"command": "echo loop"})]
    client = FakeClient([ChatResult(content="", tool_calls=tcs)] * 10)
    eng = AgentEngine(client, workspace=".", max_iter=3)
    events = list(eng.run("loop", approve=lambda p: True))
    assert events[-1]["type"] == "stop"
