"""工作区快照：捕获当前 git 状态、目录结构、关键文件清单。"""
from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, Field

IGNORE_DIRS = {
    ".git",
    "__pycache__",
    ".venv",
    "venv",
    "env",
    "node_modules",
    ".mypy_cache",
    ".pytest_cache",
    "build",
    "dist",
}
MAX_TREE_DEPTH = 3
MAX_TREE_ENTRIES = 400


def _is_ignored(name: str) -> bool:
    if name in IGNORE_DIRS:
        return True
    # 形如 xxx.egg-info 的构建产物目录
    if name.endswith(".egg-info"):
        return True
    return False


class WorkspaceSnapshot(BaseModel):
    root: str
    generated_at: str
    git: dict
    tree: list[str]
    files: list[str]
    notes: list[str] = Field(default_factory=list)

    def to_context_block(self) -> str:
        lines = [
            "# Workspace Snapshot @ " + self.generated_at,
            "root: " + self.root,
            "## git",
            json.dumps(self.git, ensure_ascii=False, indent=2),
            "## tree (top levels)",
            *self.tree,
            "## key files",
            *self.files,
        ]
        if self.notes:
            lines += ["## notes", *self.notes]
        return "\n".join(lines)


def _run_git(root: Path, args: list[str]) -> str | None:
    try:
        out = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if out.returncode == 0:
            return out.stdout.strip()
    except Exception:
        pass
    return None


def snapshot_workspace(
    root: str | os.PathLike = ".", *, depth: int = MAX_TREE_DEPTH
) -> WorkspaceSnapshot:
    root = Path(root).resolve()
    git = {
        "branch": _run_git(root, ["rev-parse", "--abbrev-ref", "HEAD"]) or "unknown",
        "commit": _run_git(root, ["rev-parse", "--short", "HEAD"]) or "unknown",
        "status_short": _run_git(root, ["status", "--short"]) or "",
        "ahead_behind": _run_git(
            root, ["rev-list", "--left-right", "--count", "@{upstream}...HEAD"]
        )
        or "",
    }

    tree: list[str] = []
    files: list[str] = []
    notes: list[str] = []

    def walk(p: Path, d: int) -> None:
        if d > depth:
            return
        try:
            entries = sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name))
        except PermissionError:
            return
        for e in entries:
            if _is_ignored(e.name):
                continue
            if e.is_dir():
                tree.append("  " * d + f"[dir] {e.name}")
                if len(tree) < MAX_TREE_ENTRIES:
                    walk(e, d + 1)
            else:
                tree.append("  " * d + f"[file] {e.name}")
                files.append(str(e.relative_to(root)))

    walk(root, 0)
    if len(tree) >= MAX_TREE_ENTRIES:
        notes.append("tree truncated at MAX_TREE_ENTRIES")

    return WorkspaceSnapshot(
        root=str(root),
        generated_at=datetime.now(timezone.utc).isoformat(),
        git=git,
        tree=tree,
        files=files,
        notes=notes,
    )
