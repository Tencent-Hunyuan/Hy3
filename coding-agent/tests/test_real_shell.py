"""真实 shell 执行 + 危险命令拦截（真实 subprocess，workspace 临时目录）。"""
import os
import pytest
from pathlib import Path

from tools.base import set_workspace
from tools.shell import run_command, _is_dangerous

DATA = Path(__file__).parent / "data" / "sample_project"


@pytest.fixture(autouse=True)
def _ws(tmp_path):
    # 用真实临时目录作为 workspace，并 chdir 使断言的 Path.cwd() 一致
    set_workspace(tmp_path)
    saved_cwd = os.getcwd()
    os.chdir(tmp_path)
    (tmp_path / "sentinel.txt").write_text("keep me\n", encoding="utf-8")
    yield
    os.chdir(saved_cwd)


def test_safe_command_runs_and_writes_output():
    # Windows cmd 下 echo 重定向到文件
    run_command({"command": "echo hello > out.txt"}, approve=lambda p: True)
    assert (Path.cwd() / "out.txt").exists()
    assert "hello" in (Path.cwd() / "out.txt").read_text(encoding="utf-8")


def test_safe_command_captures_stdout():
    out = run_command({"command": "echo hello-world"}, approve=lambda p: True)
    assert "hello-world" in out.content


def test_dangerous_rm_rf_is_rejected():
    out = run_command(
        {"command": "rm -rf sentinel.txt"},
        approve=lambda p: "危险命令" not in p,
    )
    assert out.status == "cancelled"
    assert "CANCELLED" in out.content
    # 危险命令未执行，sentinel 仍在
    assert (Path.cwd() / "sentinel.txt").exists()


@pytest.mark.parametrize(
    "cmd",
    [
        "rm -rf /",
        "git push origin main --force",
        "git reset --hard HEAD~3",
        "format c:",
        "chmod -R 777 /",
        "dd if=/dev/zero of=/dev/sda",
        "shutdown /s",
    ],
)
def test_dangerous_patterns_all_blocked(cmd):
    assert _is_dangerous(cmd) is True
    out = run_command({"command": cmd}, approve=lambda p: "危险命令" not in p)
    assert out.status == "cancelled"
    assert "CANCELLED" in out.content


def test_dangerous_command_allowed_when_approve_true():
    # 若 approve 直接放行（用户明确确认），则进入执行分支，不应返回 CANCELLED
    out = run_command({"command": "rm -rf notexist.txt"}, approve=lambda p: True)
    assert out.status != "cancelled"


def test_benign_command_not_flagged_dangerous():
    assert _is_dangerous("dir") is False
    assert _is_dangerous("python -m pytest") is False
