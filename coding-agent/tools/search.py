"""search_code：基于 ripgrep 的代码库检索（缺失时回退到 Python 实现）。"""
from __future__ import annotations

import fnmatch
import os
import re
import shutil
import subprocess

from pathlib import Path

from tools.base import ToolResult, err, ok, tool, resolve_path, within_workspace
import tools.base as base

_SKIP_DIRS = {".git", "node_modules", "__pycache__", ".coding-agent-index", ".venv", "venv"}


def _python_search(pattern: str, root: str, glob: str | None) -> list[str]:
    results: list[str] = []
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in _SKIP_DIRS]
        for f in files:
            if glob and not fnmatch.fnmatch(f, glob):
                continue
            fp = os.path.join(dirpath, f)
            try:
                with open(fp, encoding="utf-8", errors="ignore") as fh:
                    for i, line in enumerate(fh, 1):
                        if re.search(pattern, line):
                            results.append(f"{fp}:{i}:{line.rstrip()}")
                            if len(results) >= 500:
                                return results
            except Exception:
                continue
    return results


@tool(
    "search_code",
    "用正则在工作目录内检索代码，返回 文件:行号:匹配。优先 ripgrep，缺失时回退 Python。",
    {
        "type": "object",
        "properties": {
            "pattern": {"type": "string", "description": "正则表达式"},
            "path": {
                "type": "string",
                "description": "检索起始路径，默认 workspace 根",
            },
            "glob": {
                "type": "string",
                "description": "文件名通配，如 *.py",
            },
        },
        "required": ["pattern"],
    },
)
def search_code(args: dict, approve) -> "ToolResult":
    pattern = args["pattern"]
    path = args.get("path") or "."
    glob = args.get("glob")
    root = resolve_path(path)
    if not within_workspace(root):
        return err("permission_denied", f"不允许检索 workspace 之外的路径: {root}")
    root = str(root)

    rg = shutil.which("rg")
    if rg:
        cmd = [rg, "--line-number", "--with-filename", "-S", pattern, root]
        if glob:
            cmd += ["-g", glob]
        try:
            r = subprocess.run(
                cmd, capture_output=True, text=True, timeout=30, cwd=str(base.WORKSPACE)
            )
            if r.returncode == 0:
                lines = r.stdout.strip().splitlines()[:200]
                return ok("\n".join(lines)) if lines else ok("(无匹配)")
            if r.returncode == 1:
                return ok("(无匹配)")
        except Exception:
            pass

    # 回退
    results = _python_search(pattern, root, glob)
    return ok("\n".join(results)) if results else ok("(无匹配)")
