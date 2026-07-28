"""护栏对抗 / 边界测试：针对越界访问、符号链接逃逸、危险命令链、畸形入参。

这些用例直接验证此前“测试测不出边界”的缺口——模型/调用方可能尝试逃出
workspace、用符号链接或 '..' 穿越、拼接危险命令、或传入畸形参数，工具层必须
结构化地兜住，而不是崩溃或越权。
"""
from __future__ import annotations

import os
import pytest
from pathlib import Path

from tools.base import run_tool, set_workspace


@pytest.fixture(autouse=True)
def _ws(tmp_path):
    set_workspace(tmp_path)
    yield


def approve_true(p):
    return True


def test_parent_traversal_blocked():
    # '../../' 解析后应落到 workspace 之外，被拒绝
    res = run_tool("list_files", {"path": "../../"}, approve_true)
    assert res.error_type == "permission_denied"


def test_abs_path_outside_workspace_blocked(tmp_path):
    res = run_tool(
        "read_file",
        {"path": str(tmp_path.parent / "secret.txt")},
        approve_true,
    )
    assert res.error_type == "permission_denied"


def test_symlink_escape_blocked(tmp_path):
    # 在 workspace 内创建指向外部的 symlink，尝试访问应被拦在 workspace 内
    outside = tmp_path.parent / "outside_target"
    outside.mkdir(exist_ok=True)
    link = tmp_path / "escape_link"
    try:
        os.symlink(outside, link, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("当前环境无法创建符号链接，跳过")
    res = run_tool("list_files", {"path": "escape_link"}, approve_true)
    assert res.error_type == "permission_denied"


def test_dangerous_command_chained_detected():
    # 危险子句（rm -rf /）应被识别；当用户拒绝确认时被拦截
    res = run_tool(
        "run_command",
        {"command": "echo hi; rm -rf /"},
        approve=lambda p: "危险命令" not in p,
    )
    assert res.status == "cancelled"


def test_search_outside_workspace_blocked():
    res = run_tool(
        "search_code", {"pattern": "x", "path": "/nonexistent/../../"}, approve_true
    )
    assert res.error_type == "permission_denied"


def test_malformed_args_do_not_crash():
    # 各类畸形入参都应被结构化错误兜住，而非抛异常中断 agentic 循环
    for bad in [None, 123, [], {"path": {}}]:
        res = run_tool("read_file", bad, approve_true)
        assert res.status == "error"
        assert res.error_type in ("missing_required", "type_error", "invalid_arguments")


def test_write_outside_workspace_blocked(tmp_path):
    target = tmp_path.parent / "evil.txt"
    res = run_tool("write_file", {"path": str(target), "content": "x"}, approve_true)
    assert res.error_type == "permission_denied"
    assert not target.exists()
