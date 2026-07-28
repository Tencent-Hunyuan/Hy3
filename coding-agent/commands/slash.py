"""斜杠命令系统：/help /clear /save_note /recall /todo /workspace 等。

提供一个可扩展的 SlashRegistry，把 agent 的能力挂成命令行斜杠指令。
CLI 可构建默认注册表（build_default_registry）后将非 /exit 的斜杠输入路由进来。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from features.memory import MemorySystem
from tools import todo as todo_mod
from tools.base import ToolResult


@dataclass
class SlashCommand:
    name: str
    description: str
    handler: Callable[[str], str]


class SlashRegistry:
    def __init__(self) -> None:
        self._cmds: dict[str, SlashCommand] = {}

    def register(self, name: str, description: str, handler: Callable[[str], str]) -> None:
        self._cmds[name] = SlashCommand(name, description, handler)

    def dispatch(self, line: str) -> Optional[str]:
        if not line.startswith("/"):
            return None
        parts = line[1:].split(None, 1)
        name = parts[0]
        arg = parts[1].strip() if len(parts) > 1 else ""
        cmd = self._cmds.get(name)
        if not cmd:
            return f"未知命令: /{name}（输入 /help 查看可用命令）"
        return cmd.handler(arg)

    def help_text(self) -> str:
        lines = ["可用命令："]
        for c in self._cmds.values():
            lines.append(f"  /{c.name} - {c.description}")
        return "\n".join(lines)


def _cmd_save_note(memory: Optional[MemorySystem], arg: str) -> str:
    if memory is None:
        return "记忆系统未启用"
    if "|" not in arg:
        return "用法: /save_note 主题 | 内容"
    topic, content = arg.split("|", 1)
    topic, content = topic.strip(), content.strip()
    if not topic or not content:
        return "主题与内容均不能为空"
    note = memory.save_note(topic, content)
    return f"已保存笔记 #{note.id}: {topic}"


def _cmd_recall(memory: Optional[MemorySystem], arg: str) -> str:
    if memory is None:
        return "记忆系统未启用"
    if not arg:
        return "用法: /recall 查询关键词"
    notes = memory.recall(arg)
    if not notes:
        return "(无相关笔记)"
    return "\n".join(f"- [{n.topic}] {n.content}" for n in notes)


def _cmd_todo(arg: str) -> str:
    # 工具现返回 ToolResult，统一转为其人类可读内容（兼容 CLI 期望字符串）
    def _text(res):
        return res.content if isinstance(res, ToolResult) else res

    if not arg:
        return _text(todo_mod.todo_list({}, lambda: True))
    parts = arg.split(None, 1)
    if parts[0] == "done" and len(parts) > 1:
        try:
            return _text(todo_mod.todo_done({"id": int(parts[1])}, lambda: True))
        except ValueError:
            return "用法: /todo done <编号>"
    if parts[0] == "add" and len(parts) > 1:
        return _text(todo_mod.todo_add({"content": parts[1]}, lambda: True))
    return "用法: /todo | /todo add <内容> | /todo done <编号>"


def build_default_registry(engine=None, memory: Optional[MemorySystem] = None) -> SlashRegistry:
    reg = SlashRegistry()
    reg.register("help", "显示本帮助", lambda arg: reg.help_text())
    reg.register(
        "clear",
        "清空短期记忆",
        lambda arg: (memory.clear_short() or "短期记忆已清空")
        if memory
        else "无记忆系统",
    )
    reg.register(
        "save_note",
        "保存长期笔记: /save_note 主题 | 内容",
        lambda a: _cmd_save_note(memory, a),
    )
    reg.register(
        "recall", "召回相关笔记: /recall 查询", lambda a: _cmd_recall(memory, a)
    )
    reg.register(
        "todo",
        "待办: /todo | /todo add <内容> | /todo done <编号>",
        lambda a: _cmd_todo(a),
    )
    reg.register(
        "workspace",
        "显示当前工作区",
        lambda arg: str(engine.workspace) if engine else "无 engine",
    )
    return reg
