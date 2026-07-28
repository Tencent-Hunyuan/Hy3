"""真实工作区快照：在 tests/data/sample_project 上跑真实快照逻辑。"""
from pathlib import Path

from core.workspace import snapshot_workspace

DATA = Path(__file__).parent / "data" / "sample_project"


def test_snapshot_lists_files_and_tree():
    snap = snapshot_workspace(DATA)
    # 真实工程中存在的文件应被列出
    assert any("main.py" in f for f in snap.files)
    assert any("config.json" in f for f in snap.files)
    assert "README.md" in snap.files
    # 树结构应包含目录与文件标记
    joined = "\n".join(snap.tree)
    assert "[dir] src" in joined or "src" in joined
    assert "[file] main.py" in joined


def test_snapshot_ignores_pycache():
    snap = snapshot_workspace(DATA)
    # 不应包含 build 产物目录
    assert not any("__pycache__" in t for t in snap.tree)


def test_snapshot_context_block_renders():
    snap = snapshot_workspace(DATA)
    block = snap.to_context_block()
    assert "# Workspace Snapshot" in block
    assert "## git" in block
    assert "## tree" in block
    assert "## key files" in block
    # git 在无仓库环境下应优雅降级为 unknown
    assert "unknown" in block or "branch" in block
