"""file_edit：write_file（整体覆盖）与 patch_file（精确替换）。

两者都会在落盘前展示 unified diff，并通过 approve 回调请求用户确认；
落盘路径强制限制在 workspace 内，防止越权写。
"""
from __future__ import annotations

import difflib

from tools.base import ToolResult, cancelled, err, ok, tool, resolve_path, within_workspace


def _diff(old: str, new: str, name: str) -> str:
    return "\n".join(
        difflib.unified_diff(
            old.splitlines(),
            new.splitlines(),
            fromfile=name,
            tofile=name,
            lineterm="",
        )
    )


@tool(
    "write_file",
    "写入完整内容到文件（新建或覆盖）。会展示 diff 并请求确认。",
    {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "目标路径（相对 workspace 或绝对）"},
            "content": {"type": "string", "description": "完整文件内容"},
        },
        "required": ["path", "content"],
    },
)
def write_file(args: dict, approve) -> "ToolResult":
    p = resolve_path(args["path"])
    if not within_workspace(p):
        return err("permission_denied", f"不允许写入 workspace 之外的路径: {p}")
    content = args.get("content", "")
    existed = p.exists()
    old = p.read_text(encoding="utf-8") if existed else ""
    if existed and old == content:
        return ok(f"无变化（内容相同）: {p}")

    diff = _diff(old, content, str(p))
    prompt = f"写入文件 {p}（{'覆盖' if existed else '新建'}）:\n{diff}"
    if not approve(prompt):
        return cancelled("用户取消了写入。")

    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return ok(f"{'已覆盖' if existed else '已创建'} {p}（{len(content)} 字符）")


@tool(
    "patch_file",
    "将文件中【唯一】出现的 old 子串替换为 new，并展示 diff 请求确认。",
    {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "目标路径（相对 workspace 或绝对）"},
            "old": {"type": "string", "description": "要替换的唯一子串"},
            "new": {"type": "string", "description": "替换后的新内容"},
        },
        "required": ["path", "old", "new"],
    },
)
def patch_file(args: dict, approve) -> "ToolResult":
    p = resolve_path(args["path"])
    if not within_workspace(p):
        return err("permission_denied", f"不允许写入 workspace 之外的路径: {p}")
    if not p.exists():
        return err("not_found", f"文件不存在: {p}")

    content = p.read_text(encoding="utf-8")
    old = args["old"]
    new = args["new"]

    if old not in content:
        return err("not_found", f"未找到子串: {old[:80]!r}")
    count = content.count(old)
    if count > 1:
        return err("invalid_arguments", f"子串出现 {count} 次，必须唯一: {old[:80]!r}")

    new_content = content.replace(old, new, 1)
    diff = _diff(content, new_content, str(p))
    prompt = f"修补文件 {p}:\n{diff}"
    if not approve(prompt):
        return cancelled("用户取消了修补。")

    p.write_text(new_content, encoding="utf-8")
    return ok(f"已修补 {p}")
