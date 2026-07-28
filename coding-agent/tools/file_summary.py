"""文件摘要召回工具：用一次廉价的结构化摘要替代再次整读大文件。"""
from __future__ import annotations

from tools.base import ToolResult, ok, resolve_path, tool
from features.file_summary import default_store


@tool(
    "recall_file",
    "若本会话已读取过该文件，返回其摘要（行数、大小、关键 def/class 符号、前若干行），"
    "避免重复整读大文件、节省上下文。若尚未读过，提示改用 read_file 获取全文。",
    {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "文件相对或绝对路径"},
        },
        "required": ["path"],
    },
)
def recall_file(args: dict, approve) -> "ToolResult":
    s = default_store().recall(str(resolve_path(args["path"])))
    if s is None:
        return ok(f"本会话尚未读取过 {args['path']}，请改用 read_file 获取全文。")
    summary_text = (
        f"[文件摘要] {s.path}\n"
        f"行数: {s.line_count}  大小: {s.size} bytes\n"
        f"符号: {', '.join(s.symbols) if s.symbols else '(无 def/class)'}\n"
        f"---\n{s.snippet}"
    )
    return ok(summary_text, meta={"line_count": s.line_count, "symbols": s.symbols})
