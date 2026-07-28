"""list_files：列出目录内容，限制在工作区内。"""
from __future__ import annotations

from tools.base import ToolResult, err, ok, resolve_path, tool, within_workspace

_SKIP = {".git", "__pycache__", ".venv", "venv", "node_modules"}


@tool(
    "list_files",
    "列出目录内的文件与子目录（d=目录, f=文件），限制在 workspace 内；"
    "可递归。适合快速了解目录结构。",
    {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "目录路径（相对 workspace 或绝对），默认 workspace 根",
            },
            "recursive": {
                "type": "boolean",
                "description": "是否递归列出，默认 false",
            },
        },
    },
)
def list_files(args: dict, approve) -> "ToolResult":
    p = resolve_path(args.get("path") or ".")
    if not within_workspace(p):
        return err("permission_denied", f"路径超出 workspace: {p}")
    if not p.exists():
        return err("not_found", f"路径不存在: {p}")
    if not p.is_dir():
        return err("not_a_dir", f"不是目录: {p}")

    recursive = bool(args.get("recursive", False))
    entries: list[str] = []
    if recursive:
        for sub in sorted(p.rglob("*")):
            if any(part in _SKIP for part in sub.parts):
                continue
            rel = sub.relative_to(p)
            entries.append(("d" if sub.is_dir() else "f") + " " + str(rel))
    else:
        for sub in sorted(p.iterdir()):
            entries.append(("d" if sub.is_dir() else "f") + " " + sub.name)

    if not entries:
        return ok("(空目录)")
    return ok("\n".join(entries))
