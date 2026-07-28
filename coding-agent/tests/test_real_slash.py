"""真实斜杠命令注册表：/help /todo /save_note /recall /workspace /未知。"""
import pytest
from pathlib import Path

from tools import todo as todo_mod
from features.memory import MemorySystem
from commands.slash import build_default_registry


@pytest.fixture(autouse=True)
def _reset(tmp_path):
    todo_mod._reset()
    yield
    todo_mod._reset()


def _reg(tmp_path):
    mem = MemorySystem(workspace=tmp_path, long_dir=tmp_path / "mem")
    return build_default_registry(memory=mem)


def test_help_lists_commands(tmp_path):
    out = _reg(tmp_path).dispatch("/help")
    assert "可用命令" in out
    assert "/todo" in out
    assert "/save_note" in out


def test_todo_add_and_list_via_slash(tmp_path):
    reg = _reg(tmp_path)
    r = reg.dispatch("/todo add 写报告")
    assert "已添加待办 #1" in r
    listing = reg.dispatch("/todo")
    assert "[ ] #1 写报告" in listing


def test_todo_done_via_slash(tmp_path):
    reg = _reg(tmp_path)
    reg.dispatch("/todo add 任务")
    r = reg.dispatch("/todo done 1")
    assert "已标记完成 #1" in r


def test_save_note_and_recall(tmp_path):
    reg = _reg(tmp_path)
    r = reg.dispatch("/save_note 项目代号|Hy3 混元")
    assert "已保存笔记" in r
    out = reg.dispatch("/recall 项目代号")
    assert "Hy3 混元" in out


def test_recall_empty_returns_none_marker(tmp_path):
    reg = _reg(tmp_path)
    out = reg.dispatch("/recall 不存在的东西")
    assert "无相关笔记" in out


def test_save_note_requires_pipe(tmp_path):
    reg = _reg(tmp_path)
    out = reg.dispatch("/save_note 只有主题没有内容")
    assert "用法" in out


def test_workspace_command(tmp_path):
    reg = _reg(tmp_path)
    # build_default_registry 在无 engine 时返回"无 engine"
    out = reg.dispatch("/workspace")
    assert "engine" in out.lower()


def test_unknown_command(tmp_path):
    reg = _reg(tmp_path)
    out = reg.dispatch("/notacommand")
    assert "未知命令" in out


def test_non_slash_returns_none(tmp_path):
    reg = _reg(tmp_path)
    assert reg.dispatch("普通文本") is None
