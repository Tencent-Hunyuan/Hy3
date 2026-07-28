"""resume 时文件系统对账：写成功但磁盘缺失应被发现并提示（避免‘以为成了实际没成’）。"""
from __future__ import annotations

import pytest
from pathlib import Path

from agent.agent import AgentEngine
from agent.llm_client import ChatResult, ToolCall
from core.session_store import Session, Turn, reconcile_fs
from tools.base import set_workspace


# ---- 单元测试：reconcile_fs ----
def _session_with_write_ok(text: str) -> Session:
    s = Session()
    s.turns.append(Turn(role="user", content="写文件"))
    s.turns.append(Turn(role="assistant", content="调用 write_file"))
    s.turns.append(Turn(role="tool", content=text))
    return s


def test_reconcile_flags_missing_file(tmp_path):
    target = tmp_path / "gone.txt"
    notes = reconcile_fs(_session_with_write_ok(f"已创建 {target}（5 字符）"), tmp_path)
    assert notes, "缺失文件应产生校验提示"
    assert str(target) in notes[0]


def test_reconcile_no_note_when_file_exists(tmp_path):
    target = tmp_path / "ok.txt"
    target.write_text("x", encoding="utf-8")
    notes = reconcile_fs(_session_with_write_ok(f"已创建 {target}（1 字符）"), tmp_path)
    assert notes == []


@pytest.mark.parametrize("verb", ["已创建", "已覆盖", "已修补"])
def test_reconcile_handles_all_write_verbs(tmp_path, verb):
    target = tmp_path / "a.py"
    notes = reconcile_fs(_session_with_write_ok(f"{verb} {target}"), tmp_path)
    assert notes, f"{verb} 也应被对账"


# ---- 集成测试：AgentEngine 跨 resume 注入对账提示 ----
class FakeClient:
    def __init__(self, results):
        self._results = list(results)
        self.calls = 0

    def chat(self, messages, tools=None):
        self.calls += 1
        return self._results.pop(0)


def test_resume_injects_reconcile_note(tmp_path):
    set_workspace(tmp_path)
    target = tmp_path / "f.txt"

    # 第一次运行：写文件成功并落盘
    tc = ToolCall(id="c1", name="write_file", arguments={"path": "f.txt", "content": "hi"})
    client = FakeClient([ChatResult(content="", tool_calls=[tc]), ChatResult(content="已完成")])
    engine = AgentEngine(
        client, tmp_path, auto_approve=True, session_dir=tmp_path / "sessions"
    )
    list(engine.run("写 f.txt"))
    assert target.exists(), "第一次运行应已创建文件"

    # 模拟崩溃/外部删除：文件没了
    target.unlink()

    # 第二次运行带 resume：应检测到文件缺失并注入提示
    client2 = FakeClient([ChatResult(content="继续")])
    engine2 = AgentEngine(
        client2,
        tmp_path,
        auto_approve=True,
        session_dir=tmp_path / "sessions",
        resume=True,
    )
    list(engine2.run("继续"))

    # 历史中应包含恢复校验提示（而非盲目信任“已创建”）
    assert any(
        "[恢复校验]" in h["content"] for h in engine2.history
    ), "resume 后未注入文件系统对账提示"
