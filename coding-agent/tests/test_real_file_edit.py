"""真实数据驱动：write_file / patch_file 在真实磁盘上落盘、展示 diff、请求确认。"""
from __future__ import annotations

import pytest
from pathlib import Path

from tools.base import set_workspace
from tools.file_edit import patch_file, write_file


@pytest.fixture(autouse=True)
def _ws(tmp_path):
    set_workspace(tmp_path)
    yield


def test_write_new_file(tmp_path):
    out = write_file({"path": "a.txt", "content": "hello"}, approve=lambda p: True)
    assert out.status == "ok"
    assert "已创建" in out.content
    assert (tmp_path / "a.txt").read_text(encoding="utf-8") == "hello"


def test_write_overwrite(tmp_path):
    (tmp_path / "a.txt").write_text("old", encoding="utf-8")
    out = write_file({"path": "a.txt", "content": "new"}, approve=lambda p: True)
    assert out.status == "ok"
    assert "已覆盖" in out.content
    assert (tmp_path / "a.txt").read_text(encoding="utf-8") == "new"


def test_write_cancel(tmp_path):
    out = write_file({"path": "a.txt", "content": "x"}, approve=lambda p: False)
    assert out.status == "cancelled"
    assert "CANCELLED" in out.content
    assert not (tmp_path / "a.txt").exists()


def test_patch_unique_substring(tmp_path):
    (tmp_path / "f.py").write_text("def foo():\n    return 1\n", encoding="utf-8")
    out = patch_file(
        {"path": "f.py", "old": "return 1", "new": "return 2"},
        approve=lambda p: True,
    )
    assert out.status == "ok"
    assert "已修补" in out.content
    assert "return 2" in (tmp_path / "f.py").read_text(encoding="utf-8")


def test_patch_must_be_unique(tmp_path):
    (tmp_path / "f.py").write_text("x x x", encoding="utf-8")
    out = patch_file({"path": "f.py", "old": "x", "new": "y"}, approve=lambda p: True)
    assert out.error_type == "invalid_arguments"
    assert "必须唯一" in out.content


def test_patch_missing_substring(tmp_path):
    (tmp_path / "f.py").write_text("abc", encoding="utf-8")
    out = patch_file({"path": "f.py", "old": "zzz", "new": "y"}, approve=lambda p: True)
    assert out.error_type == "not_found"
    assert "未找到" in out.content


def test_write_rejects_outside_workspace(tmp_path):
    target = Path("C:/nonexistent_outside/evil.txt")
    out = write_file({"path": str(target), "content": "x"}, approve=lambda p: True)
    assert out.error_type == "permission_denied"
    assert "不允许写入" in out.content
