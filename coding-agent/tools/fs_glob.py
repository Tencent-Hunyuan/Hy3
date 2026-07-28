"""glob：按通配符查找文件，限制在工作区内。"""
from __future__ import annotations

from tools.base import err, ok, resolve_path, tool, within_workspace


@tool(
    "glob",
    "按 glob 模式（如 '**/*.py'、'src/**/*.ts'）查找文件，限制在 workspace 内；"
    "返回匹配的文件相对路径，每行一个。",
    {
        "type": "object",
        "properties": {
            "pattern": {
                "type": "string",
                "description": "glob 模式，如 '**/*.py'",
            },
            "path": {
                "type": "string",
                "description": "起始目录，默认 workspace 根",
            },
        },
        "required": ["pattern"],
    },
)
def glob_files(args: dict, approve) -> "ToolResult":
    root = resolve_path(args.get("path") or ".")
    if not within_workspace(root):
        return err("permission_denied", f"路径超出 workspace: {root}")
    pattern = args["pattern"]
    try:
        matches = sorted(root.glob(pattern))
    except Exception as e:
        return err("execution_error", f"glob 失败: {e}")
    files = [
        str(m.relative_to(root)).replace("\\", "/") for m in matches if m.is_file()
    ]
    if not files:
        return ok("(无匹配)")
    return ok("\n".join(files))
