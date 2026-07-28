"""真实数据驱动的工具测试：让真实的 fs 工具在 tests/data/sample_project 上真正执行。"""
from __future__ import annotations

import pytest
from pathlib import Path

from tools.base import dispatch, set_workspace
from tools.file_read import read_file
from tools.fs_glob import glob_files
from tools.fs_list import list_files

DATA = Path(__file__).parent / "data" / "sample_project"


@pytest.fixture(autouse=True)
def _ws():
    set_workspace(DATA)
    yield


def test_list_files_top_level():
    out = list_files({"path": "."}, approve=lambda p: True)
    assert "f main.py" in out.content
    assert "d src" in out.content
    assert "d utils" in out.content
    assert "f README.md" in out.content


def test_list_files_recursive():
    out = list_files({"path": ".", "recursive": True}, approve=lambda p: True)
    # Windows 上递归路径用反斜杠，这里只校验关键片段
    assert "app.py" in out.content
    assert "helper.py" in out.content
    assert "__init__.py" in out.content


def test_glob_py_files():
    out = glob_files({"pattern": "**/*.py"}, approve=lambda p: True)
    files = out.content.splitlines()
    assert "main.py" in files
    assert "src/app.py" in files
    assert "utils/helper.py" in files
    # 不应匹配到目录
    assert not any(f.endswith("/") for f in files)


def test_read_file_real():
    out = read_file({"path": "main.py"}, approve=lambda p: True)
    assert "lines]" in out.content
    assert "def fib" in out.content
    assert "def factorial" in out.content


def test_read_file_offset_limit():
    out = read_file({"path": "main.py", "offset": 1, "limit": 12}, approve=lambda p: True)
    # 只读前若干行，应包含 def fib，但不应包含末尾的 __all__
    assert "def fib" in out.content
    assert "__all__" not in out.content


def test_dispatch_end_to_end_on_real_file():
    out = dispatch("read_file", {"path": "README.md"}, approve=lambda p: True)
    assert "# Sample Project" in out
    assert "config.json" in out
