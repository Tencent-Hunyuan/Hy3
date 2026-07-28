"""AgentEngine 整合记忆/上下文/会话/重复守卫的集成测试（用 fake client）。"""
from __future__ import annotations

from agent.agent import AgentEngine
from agent.llm_client import ChatResult, ToolCall
from tools.base import set_workspace


class FakeClient:
    def __init__(self, results):
        self._results = list(results)
        self.calls = 0

    def chat(self, messages, tools=None):
        self.calls += 1
        return self._results.pop(0)


def test_run_final_path(tmp_path):
    set_workspace(tmp_path)
    client = FakeClient([ChatResult(content="任务完成")])
    engine = AgentEngine(client, tmp_path)
    events = list(engine.run("帮我做点事"))
    assert any(e["type"] == "final" and "任务完成" in e["content"] for e in events)
    # 记忆短期已记录用户消息
    assert any("帮我做点事" in m["content"] for m in engine.memory._short)


def test_repetition_guard_stops_loop(tmp_path):
    set_workspace(tmp_path)
    (tmp_path / "a.txt").write_text("data", encoding="utf-8")

    tc = ToolCall(id="c1", name="read_file", arguments={"path": "a.txt"})
    results = [ChatResult(content="", tool_calls=[tc]) for _ in range(5)]
    client = FakeClient(results)
    engine = AgentEngine(client, tmp_path)
    events = list(engine.run("读文件"))

    stops = [e for e in events if e["type"] == "stop"]
    assert stops, "应当因重复调用而停止"
    assert "死循环" in stops[0]["content"]
    # 不应真的循环满 max_iter
    assert client.calls < engine.max_iter


def test_context_manager_does_not_break_run(tmp_path):
    set_workspace(tmp_path)
    # 极小预算，触发折叠路径，但仍应正常产出 final
    client = FakeClient([ChatResult(content="ok")])
    engine = AgentEngine(client, tmp_path, max_context_tokens=1)
    events = list(engine.run("hi"))
    assert any(e["type"] == "final" for e in events)
