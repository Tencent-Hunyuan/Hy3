"""工具单元测试：文件读写/编辑、Shell 安全、检索。无需真实 LLM。"""
import pytest

from tools import dispatch, set_workspace


@pytest.fixture(autouse=True)
def ws(tmp_path):
    set_workspace(tmp_path)
    yield tmp_path


def approve_true(prompt):
    return True


def approve_false(prompt):
    return False


def test_read_file(ws):
    f = ws / "a.txt"
    f.write_text("line1\nline2\nline3\n", encoding="utf-8")
    out = dispatch("read_file", {"path": str(f)}, approve_true)
    assert "line1" in out and "3 lines" in out


def test_read_missing(ws):
    out = dispatch("read_file", {"path": str(ws / "nope.txt")}, approve_true)
    assert "ERROR" in out


def test_write_file(ws):
    f = ws / "b.txt"
    out = dispatch("write_file", {"path": str(f), "content": "hello"}, approve_true)
    assert f.exists() and f.read_text() == "hello"
    assert "已创建" in out


def test_write_outside_workspace(ws, tmp_path):
    other = tmp_path.parent / "outside.txt"
    out = dispatch("write_file", {"path": str(other), "content": "x"}, approve_true)
    assert "不允许" in out and not other.exists()


def test_patch_file(ws):
    f = ws / "c.txt"
    f.write_text("foo bar baz", encoding="utf-8")
    out = dispatch("patch_file", {"path": str(f), "old": "bar", "new": "QUX"}, approve_true)
    assert "QUX" in f.read_text()
    assert "已修补" in out


def test_patch_not_unique(ws):
    f = ws / "d.txt"
    f.write_text("ab ab ab", encoding="utf-8")
    out = dispatch("patch_file", {"path": str(f), "old": "ab", "new": "x"}, approve_true)
    assert "必须唯一" in out


def test_patch_cancelled(ws):
    f = ws / "e.txt"
    f.write_text("keep this", encoding="utf-8")
    out = dispatch(
        "patch_file", {"path": str(f), "old": "keep", "new": "changed"}, approve_false
    )
    assert "CANCELLED" in out and "keep this" in f.read_text()


def test_run_command(ws):
    out = dispatch("run_command", {"command": "echo hello"}, approve_true)
    assert "hello" in out


def test_dangerous_command_blocked(ws):
    out = dispatch("run_command", {"command": "rm -rf /"}, approve_false)
    assert "CANCELLED" in out


def test_dangerous_command_approved(ws):
    # 危险命令在批准后会真正执行（此处 git reset 在非仓库下报错但不被取消）
    out = dispatch("run_command", {"command": "git reset --hard"}, approve_true)
    assert "CANCELLED" not in out


def test_search_code(ws):
    f = ws / "m.py"
    f.write_text("def foo():\n    return 42\n", encoding="utf-8")
    out = dispatch(
        "search_code", {"pattern": "return 42", "glob": "*.py"}, approve_true
    )
    assert "m.py" in out and "return 42" in out


def test_unknown_tool(ws):
    out = dispatch("no_such_tool", {}, approve_true)
    assert "未知工具" in out
