"""真实代码检索（ripgrep 子进程），在 sample_project 真实源码上跑。"""
import pytest
from pathlib import Path

from tools.base import set_workspace
from tools.search import search_code as run_search

DATA = Path(__file__).parent / "data" / "sample_project"


@pytest.fixture(autouse=True)
def _ws():
    set_workspace(DATA)
    yield


def test_search_finds_definition():
    out = run_search({"pattern": "def fib", "path": "."}, approve=lambda p: True)
    assert out.status == "ok"
    assert "fib" in out.content
    # main.py 中定义 fib，结果应包含文件名
    assert "main.py" in out.content


def test_search_with_literal_flag():
    out = run_search(
        {"pattern": "def", "path": ".", "glob": "*.py"},
        approve=lambda p: True,
    )
    assert "def " in out.content
    assert "main.py" in out.content


def test_search_respects_workspace_only():
    # 试图检索 workspace 之外的路径会被拒绝（精确错误类型）
    out = run_search({"pattern": "x", "path": "../"}, approve=lambda p: True)
    assert out.error_type == "permission_denied"
    assert "ERROR" in out.content or "超出" in out.content


def test_search_no_match_returns_marker():
    out = run_search(
        {"pattern": "ZZZ_NO_SUCH_SYMBOL_999", "path": "."},
        approve=lambda p: True,
    )
    assert "无匹配" in out.content or out.content.strip() == ""
