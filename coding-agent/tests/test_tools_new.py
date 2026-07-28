"""新工具 list_files / glob / ask_user / todo_* 的测试。"""
from __future__ import annotations

import pytest

from tools import base as tb
from tools import todo as todo_mod
from tools.base import TOOLS, dispatch, set_workspace


@pytest.fixture(autouse=True)
def _ws(tmp_path):
    set_workspace(tmp_path)
    todo_mod._reset()
    yield
    todo_mod._reset()


def test_new_tools_registered():
    for name in ("list_files", "glob", "ask_user", "todo_add", "todo_list", "todo_done"):
        assert name in TOOLS


def test_list_files_flat(tmp_path):
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    out = dispatch("list_files", {"path": "."}, approve=lambda p: True)
    assert "f a.txt" in out
    assert "d sub" in out


def test_list_files_outside_workspace(tmp_path):
    out = dispatch("list_files", {"path": "/etc"}, approve=lambda p: True)
    assert "超出 workspace" in out or out.startswith("ERROR")


def test_glob_py(tmp_path):
    (tmp_path / "x.py").write_text("", encoding="utf-8")
    (tmp_path / "y.js").write_text("", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "z.py").write_text("", encoding="utf-8")
    out = dispatch("glob", {"pattern": "**/*.py"}, approve=lambda p: True)
    assert "x.py" in out
    assert "sub/z.py" in out
    assert "y.js" not in out


def test_ask_user_returns_yes_no():
    assert dispatch("ask_user", {"question": "OK?"}, approve=lambda p: True) == "yes"
    assert dispatch("ask_user", {"question": "OK?"}, approve=lambda p: False) == "no"


def test_todo_flow():
    r1 = dispatch("todo_add", {"content": "写测试"}, approve=lambda p: True)
    assert "待办 #1" in r1
    r2 = dispatch("todo_list", {}, approve=lambda p: True)
    assert "[ ] #1" in r2
    r3 = dispatch("todo_done", {"id": 1}, approve=lambda p: True)
    assert "完成 #1" in r3
    r4 = dispatch("todo_list", {}, approve=lambda p: True)
    assert "[x] #1" in r4
