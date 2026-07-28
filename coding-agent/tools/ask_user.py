"""ask_user：向用户提问。

- 提供 options 时，返回用户选中的那一项原文（如 "A"），实现真正的多选项交互；
- 不提供 options 时，退化为 yes/no 确认，返回 "yes" / "no"（向后兼容）。
"""
from __future__ import annotations

from tools.base import ToolResult, ok, tool


@tool(
    "ask_user",
    "向用户提问。提供 options（字符串数组）时返回用户选中的那一项原文（如 'A'），"
    "否则返回 'yes' 或 'no'。多选项场景（A/B/C 选择）务必传 options，不要用 yes/no 代替。",
    {
        "type": "object",
        "properties": {
            "question": {
                "type": "string",
                "description": "要问用户的问题",
            },
            "options": {
                "type": "array",
                "items": {"type": "string"},
                "description": "可选项列表；提供时返回用户选中的那一项，否则退化为 yes/no 确认",
            },
        },
        "required": ["question"],
    },
)
def ask_user(args: dict, approve, ask=None) -> ToolResult:
    options = args.get("options")
    if options:
        opts = list(options)
        if ask is not None:
            return ok(str(ask(args["question"], opts)))
        # 无交互回调（--auto / 测试）：默认选第一项，保证循环不卡死
        return ok(str(opts[0]))
    return ok("yes") if approve(args["question"]) else ok("no")
