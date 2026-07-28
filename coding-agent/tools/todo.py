"""todo_*：轻量待办清单（进程内），用于多步任务的进度管理。"""
from __future__ import annotations

from tools.base import ToolResult, err, ok, tool

_TODOS: list[dict] = []


def _reset() -> None:
    """测试用：清空待办。"""
    _TODOS.clear()


@tool(
    "todo_add",
    "添加一个待办项（content）。返回新项编号。",
    {
        "type": "object",
        "properties": {
            "content": {"type": "string", "description": "待办内容"},
        },
        "required": ["content"],
    },
)
def todo_add(args: dict, approve) -> "ToolResult":
    content = (args.get("content") or "").strip()
    if not content:
        return err("invalid_arguments", "content 不能为空")
    _TODOS.append({"id": len(_TODOS) + 1, "content": content, "done": False})
    return ok(f"已添加待办 #{len(_TODOS)}: {content}")


@tool(
    "todo_list",
    "列出所有待办项及其完成状态（[x]=已完成, [ ]=未完成）。",
    {"type": "object", "properties": {}},
)
def todo_list(args: dict, approve) -> "ToolResult":
    if not _TODOS:
        return ok("(无待办)")
    lines = [
        f"[{'x' if t['done'] else ' '}] #{t['id']} {t['content']}" for t in _TODOS
    ]
    return ok("\n".join(lines))


@tool(
    "todo_done",
    "按编号标记某个待办为已完成。",
    {
        "type": "object",
        "properties": {
            "id": {"type": "integer", "description": "待办编号"},
        },
        "required": ["id"],
    },
)
def todo_done(args: dict, approve) -> "ToolResult":
    tid = int(args["id"])
    for t in _TODOS:
        if t["id"] == tid:
            t["done"] = True
            return ok(f"已标记完成 #{tid}")
    return err("not_found", f"未找到待办 #{tid}")
