"""core/workspace.py 的测试。"""
from __future__ import annotations

import os

from core.workspace import WorkspaceSnapshot, snapshot_workspace


def test_snapshot_basic(tmp_path):
    # 造一些目录与文件，验证快照能捕捉结构与文件清单
    (tmp_path / "sub").mkdir()
    (tmp_path / "a.txt").write_text("hello", encoding="utf-8")
    (tmp_path / "sub" / "b.txt").write_text("world", encoding="utf-8")

    snap = snapshot_workspace(tmp_path, depth=3)

    assert isinstance(snap, WorkspaceSnapshot)
    assert snap.root == str(tmp_path.resolve())
    assert snap.generated_at
    # 文件清单应包含 a.txt 与 sub/b.txt
    assert "a.txt" in snap.files
    assert os.path.join("sub", "b.txt") in snap.files
    # 树应包含目录与文件标记
    assert any("[dir] sub" in line for line in snap.tree)
    assert any("[file] a.txt" in line for line in snap.tree)
    # 上下文块可序列化
    block = snap.to_context_block()
    assert "Workspace Snapshot" in block


def test_snapshot_ignores_egg_info(tmp_path):
    (tmp_path / "pkg.egg-info").mkdir()
    (tmp_path / "pkg.egg-info" / "x.txt").write_text("x", encoding="utf-8")
    (tmp_path / "real.py").write_text("", encoding="utf-8")

    snap = snapshot_workspace(tmp_path, depth=3)
    assert "pkg.egg-info" not in snap.files
    assert "real.py" in snap.files


def test_snapshot_git_fields_present(tmp_path):
    snap = snapshot_workspace(tmp_path, depth=1)
    assert set(snap.git.keys()) >= {"branch", "commit", "status_short", "ahead_behind"}
