"""文件摘要记忆层 + recall_file 工具的测试：消除‘重复读文件’。"""
from __future__ import annotations

import pytest
from pathlib import Path

from tools.base import dispatch, resolve_path, set_workspace
from features.file_summary import clear_default, default_store
from tools.file_read import read_file


@pytest.fixture(autouse=True)
def _ws(tmp_path):
    set_workspace(tmp_path)
    clear_default()
    yield
    clear_default()


def test_read_records_summary_with_symbols(tmp_path):
    (tmp_path / "m.py").write_text(
        "def foo():\n    return 1\nclass Bar:\n    pass\n", encoding="utf-8"
    )
    read_file({"path": "m.py"}, approve=lambda p: True)
    s = default_store().recall(str(resolve_path("m.py")))
    assert s is not None
    assert s.line_count == 4
    assert "foo" in s.symbols
    assert "Bar" in s.symbols


def test_recall_returns_summary_after_read(tmp_path):
    (tmp_path / "m.py").write_text("def hello():\n    pass\n", encoding="utf-8")
    dispatch("read_file", {"path": "m.py"}, approve=lambda p: True)
    out = dispatch("recall_file", {"path": "m.py"}, approve=lambda p: True)
    assert "文件摘要" in out
    assert "hello" in out


def test_recall_unread_reports_not_read(tmp_path):
    out = dispatch("recall_file", {"path": "never_read.py"}, approve=lambda p: True)
    assert "尚未读取过" in out


def test_recall_summary_is_shorter_than_full_read(tmp_path):
    big = "\n".join(f"line {i}" for i in range(200))
    (tmp_path / "big.txt").write_text(big, encoding="utf-8")
    full = dispatch("read_file", {"path": "big.txt"}, approve=lambda p: True)
    summary = dispatch("recall_file", {"path": "big.txt"}, approve=lambda p: True)
    # 摘要只保留前若干行，应明显短于全文，从而达到“免重复整读”的目的
    assert len(summary) < len(full)
    assert "省略剩余" in summary
