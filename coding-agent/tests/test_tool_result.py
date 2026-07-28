"""结构化工具结果 + 入参校验的边界测试。

这些用例直接针对此前的「不闭环」点：模型可能传缺字段 / 类型错 / 非法 JSON
同效参数，工具此前只能抛异常被兜底成一句话，模型无法分支。
"""
from __future__ import annotations

import pytest

from tools import dispatch, run_tool, set_workspace
from tools.base import ToolResult, validate_args


@pytest.fixture(autouse=True)
def _ws(tmp_path):
    set_workspace(tmp_path)
    yield tmp_path


def approve_true(p):
    return True


def approve_false(p):
    return False


# ---- 入参校验（dispatch 前，不调用工具本体）----
def test_missing_required_returns_invalid_arguments():
    res = run_tool("read_file", {}, approve_true)
    assert isinstance(res, ToolResult)
    assert res.status == "error"
    assert res.error_type == "missing_required"
    assert "path" in res.content


def test_type_error_caught_before_tool_runs():
    # read_file 的 path 必须是字符串，传一个对象应被 type_error 拦截
    res = run_tool("read_file", {"path": {"oops": 1}}, approve_true)
    assert res.error_type == "type_error"


def test_unknown_tool_error_type():
    res = run_tool("no_such_tool", {}, approve_true)
    assert res.status == "error"
    assert res.error_type == "unknown_tool"


def test_enum_violation_invalid_arguments():
    # 若某工具声明了 enum，越界值应被拦下（本仓库示例：ask_user 无 enum，
    # 这里直接用 validate_args 单测枚举分支）
    schema = {
        "type": "object",
        "properties": {"mode": {"type": "string", "enum": ["a", "b"]}},
        "required": ["mode"],
    }
    ok_, msg, etype, _ = validate_args(schema, {"mode": "z"})
    assert ok_ is False
    assert etype == "invalid_arguments"


# ---- 错误分类（工具本体返回结构化结果）----
def test_read_missing_classified_not_found(tmp_path):
    res = run_tool("read_file", {"path": str(tmp_path / "nope.txt")}, approve_true)
    assert res.status == "error"
    assert res.error_type == "not_found"
    assert "ERROR" in res.content  # 兼容旧协议前缀


def test_list_outside_workspace_permission_denied():
    res = run_tool("list_files", {"path": "/etc"}, approve_true)
    assert res.error_type == "permission_denied"


def test_write_cancelled_has_cancelled_status(tmp_path):
    f = tmp_path / "x.txt"
    res = run_tool("write_file", {"path": str(f), "content": "hi"}, approve_false)
    assert res.status == "cancelled"
    assert res.error_type == "cancelled"
    assert not f.exists()


def test_dangerous_command_blocked_is_cancelled():
    res = run_tool("run_command", {"command": "rm -rf /"}, approve_false)
    assert res.status == "cancelled"


# ---- 宽容强制转换（防回归）----
def test_integer_arg_coerced_from_string():
    # todo_done 的 id 应为整数；模型偶发传字符串 "1" 不应被误杀
    from tools import todo as todo_mod

    todo_mod._reset()
    dispatch("todo_add", {"content": "任务"}, approve_true)
    res = run_tool("todo_done", {"id": "1"}, approve_true)
    assert res.status == "ok"
    todo_mod._reset()


def test_partial_success_meta_available():
    # ask_user 正常返回 ok，status 可观测
    res = run_tool("ask_user", {"question": "OK?"}, approve_true)
    assert res.status == "ok"
    assert res.content == "yes"


# ---- dispatch 兼容层仍返回字符串 ----
def test_dispatch_returns_string_for_backward_compat():
    out = dispatch("read_file", {"path": str(__file__)}, approve_true)
    assert isinstance(out, str)
