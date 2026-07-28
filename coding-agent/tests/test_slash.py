"""commands/slash.py 的测试。"""
from __future__ import annotations

from commands.slash import SlashRegistry, build_default_registry
from features.memory import MemorySystem


class _FakeEngine:
    def __init__(self, ws):
        self.workspace = ws


def test_dispatch_unknown():
    reg = SlashRegistry()
    reg.register("ping", "pong", lambda a: "pong")
    assert reg.dispatch("/ping") == "pong"
    assert "未知命令" in reg.dispatch("/nope")


def test_help_lists_commands():
    reg = build_default_registry()
    txt = reg.dispatch("/help")
    assert "/help" in txt and "/recall" in txt


def test_save_note_and_recall(tmp_path):
    mem = MemorySystem(tmp_path, long_dir=tmp_path / "mem")
    reg = build_default_registry(memory=mem)
    r1 = reg.dispatch("/save_note git rebase | rebase 改写历史")
    assert "已保存" in r1
    r2 = reg.dispatch("/recall rebase")
    assert "rebase" in r2


def test_todo_subcommands(tmp_path):
    reg = build_default_registry()
    assert "待办 #1" in reg.dispatch("/todo add 写文档")
    assert "[ ] #1" in reg.dispatch("/todo")
    assert "完成 #1" in reg.dispatch("/todo done 1")
    assert "[x] #1" in reg.dispatch("/todo")


def test_workspace_command(tmp_path):
    reg = build_default_registry(engine=_FakeEngine(tmp_path))
    assert str(tmp_path) in reg.dispatch("/workspace")
