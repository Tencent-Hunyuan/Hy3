"""真实数据驱动的引擎集成测试：用真实的 sample_project 文件 + 真实工具，
让 AgentEngine 端到端跑一遍（LLM 仍用脚本化替身，但工具作用在真实数据上）。
"""
from __future__ import annotations

import pytest
from pathlib import Path

from agent.agent import AgentEngine
from agent.llm_client import ChatResult, ToolCall
from tools.base import set_workspace

DATA = Path(__file__).parent / "data" / "sample_project"


@pytest.fixture(autouse=True)
def _ws():
    set_workspace(DATA)
    yield


class ScriptedClient:
    """脚本化 LLM 替身：第一步请求读真实文件，第二步给出总结。"""

    def __init__(self):
        self.n = 0

    def chat(self, messages, tools=None):
        self.n += 1
        if self.n == 1:
            return ChatResult(
                content="",
                tool_calls=[ToolCall(id="t1", name="read_file", arguments={"path": "main.py"})],
            )
        return ChatResult(content="main.py 实现了 fib 与 factorial。", tool_calls=[])


def test_engine_reads_real_file_and_continues():
    eng = AgentEngine(ScriptedClient(), workspace=DATA, max_iter=5)
    events = list(eng.run("读 main.py 并总结", approve=lambda p: True))

    tool_results = [e for e in events if e["type"] == "tool_result"]
    assert tool_results, "应当产生一次真实工具结果"
    # 工具在真实 main.py 上执行，输出里包含真实源码
    assert "def fib" in tool_results[0]["content"]

    finals = [e for e in events if e["type"] == "final"]
    assert finals, "应当产出最终答复"
    assert "fib" in finals[0]["content"]
