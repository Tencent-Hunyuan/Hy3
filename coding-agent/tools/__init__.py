"""工具包：导入子模块以触发 @tool 注册，并导出注册表接口。"""
from tools.base import (
    TOOLS,
    Approver,
    ToolResult,
    ToolSpec,
    available_tools,
    dispatch,
    get_tool_schemas,
    resolve_path,
    run_tool,
    set_workspace,
    within_workspace,
)

# 导入各工具模块，触发注册（顺序无关）
from tools import file_read  # noqa: E402,F401
from tools import file_edit  # noqa: E402,F401
from tools import shell  # noqa: E402,F401
from tools import search  # noqa: E402,F401
from tools import rag  # noqa: E402,F401
from tools import fs_list  # noqa: E402,F401
from tools import fs_glob  # noqa: E402,F401
from tools import ask_user  # noqa: E402,F401
from tools import todo  # noqa: E402,F401
from tools import file_summary  # noqa: E402,F401

__all__ = [
    "TOOLS",
    "ToolSpec",
    "ToolResult",
    "Approver",
    "available_tools",
    "dispatch",
    "run_tool",
    "get_tool_schemas",
    "resolve_path",
    "set_workspace",
    "within_workspace",
]
