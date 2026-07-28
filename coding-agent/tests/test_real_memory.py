"""真实数据驱动：MemorySystem 在真实磁盘上持久化笔记并关键词召回。"""
from __future__ import annotations

from pathlib import Path

from features.memory import MemorySystem


def test_save_and_recall_real(tmp_path):
    mem = MemorySystem(workspace=tmp_path, long_dir=tmp_path / "mem")
    note = mem.save_note(
        "git 提交规范", "使用 feat:/fix: 前缀撰写 commit", tags=["git", "commit"]
    )
    # 真实落盘
    assert (tmp_path / "mem" / f"{note.id}.json").exists()

    recalled = mem.recall("git 提交")
    assert recalled, "应按关键词召回刚保存的笔记"
    assert recalled[0].topic == "git 提交规范"

    assert len(mem.all_notes()) == 1


def test_recall_no_match_returns_empty(tmp_path):
    mem = MemorySystem(workspace=tmp_path, long_dir=tmp_path / "mem")
    mem.save_note("python 装饰器", "用 @wraps 保留元数据", tags=["python"])
    assert mem.recall("rust 生命周期") == []
