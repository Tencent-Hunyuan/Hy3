"""read_file：带行号读取文件，支持行范围，避免一次性读入超大文件。"""
from __future__ import annotations

from tools.base import ToolResult, err, ok, tool, resolve_path, within_workspace
from features.file_summary import default_store


@tool(
    "read_file",
    "读取文件内容并以行号展示。支持 offset/limit 只读部分内容，避免上下文溢出。",
    {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "文件路径（相对 workspace 或绝对）"},
            "offset": {
                "type": "integer",
                "description": "起始行（1 基），默认 1",
            },
            "limit": {
                "type": "integer",
                "description": "最多读取行数，默认全部",
            },
        },
        "required": ["path"],
    },
)
def read_file(args: dict, approve) -> "ToolResult":
    p = resolve_path(args["path"])
    if not within_workspace(p):
        return err("permission_denied", f"不允许读取 workspace 之外的路径: {p}")
    if not p.exists():
        return err("not_found", f"文件不存在: {p}")
    if not p.is_file():
        return err("not_a_file", f"不是文件: {p}")
    try:
        text = p.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        text = p.read_text(encoding="utf-8", errors="replace")

    lines = text.splitlines()
    offset = max(1, int(args.get("offset", 1)))
    limit = int(args.get("limit", 0)) or len(lines)
    window = lines[offset - 1 : offset - 1 + limit]
    numbered = "\n".join(f"{offset + i:6}\t{ln}" for i, ln in enumerate(window))
    # 记录文件摘要，供 recall_file 免重复整读
    default_store().record(str(p), text)
    return ok(f"[{len(lines)} lines] {p}\n{numbered}")
