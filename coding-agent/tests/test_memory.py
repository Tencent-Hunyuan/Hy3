"""features/memory.py 的测试。"""
from __future__ import annotations

from features.memory import MemorySystem, Note


def test_short_term_roll_and_clear(tmp_path):
    mem = MemorySystem(tmp_path, max_short=3)
    for i in range(5):
        mem.push_short("user", f"m{i}")
    ctx = mem.short_context()
    # 只保留最近 3 条
    assert "m0" not in ctx
    assert "m4" in ctx
    assert ctx.count("user:") == 3
    mem.clear_short()
    assert mem.short_context() == ""


def test_long_term_save_and_recall(tmp_path):
    mem = MemorySystem(tmp_path, long_dir=tmp_path / "mem")
    mem.save_note("git rebase", "rebase 会改写提交历史", tags=["git"])
    mem.save_note("python venv", "用 python -m venv 建虚拟环境", tags=["python"])

    notes = mem.recall("如何 rebase git")
    assert notes, "应当召回相关笔记"
    assert notes[0].topic == "git rebase"

    all_n = mem.all_notes()
    assert len(all_n) == 2


def test_recall_no_match_returns_empty(tmp_path):
    mem = MemorySystem(tmp_path, long_dir=tmp_path / "mem")
    mem.save_note("rust cargo", "cargo build 编译")
    assert mem.recall("java maven") == []
