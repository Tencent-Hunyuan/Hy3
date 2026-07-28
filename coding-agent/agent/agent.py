"""Agentic 主循环：维护消息流，调用模型，解析 tool_calls，执行工具并回填。

以生成器形式产出事件（thinking / tool_call / tool_result / final / stop），
便于 CLI 实时渲染，也便于测试时断言。

Phase 1 整合：
- 短期/长期记忆（features.memory.MemorySystem）
- 上下文 token 预算管理（core.context_manager.ContextManager）
- 工具重复调用守卫（core.tool_repetition.RepetitionGuard）
- 会话持久化（core.session_store.Session）
"""
from __future__ import annotations

import json
from pathlib import Path

from agent.llm_client import ChatResult, LLMClient
from agent.prompts import SYSTEM_PROMPT
from core.context_manager import ContextManager
from core.plan_mode import PlanModeController
from features.file_summary import clear_default
from features.memory import MemorySystem
from features.skills import discover_skills, render
from core.session_store import Session, Turn, reconcile_fs
from core.tool_repetition import RepetitionGuard
from tools import get_tool_schemas, set_workspace
from tools.base import ToolResult, run_tool


class AgentEngine:
    def __init__(
        self,
        client: LLMClient,
        workspace,
        max_iter: int = 25,
        auto_approve: bool = False,
        session_dir=None,
        resume: bool = False,
        max_context_tokens: int = 60000,
        skills_dir: str = "skills",
    ) -> None:
        self.client = client
        self.workspace = Path(workspace).resolve()
        self.max_iter = max_iter
        self.auto_approve = auto_approve
        self.history: list[dict] = []

        self.memory = MemorySystem(self.workspace)
        self.context = ContextManager(max_context_tokens or 60000)
        self.skills = discover_skills(skills_dir)
        self.repetition = RepetitionGuard()
        self.plan_mode = PlanModeController()
        self._MUTATING_TOOLS = {
            "write_file",
            "patch_file",
            "shell",
            "todo_add",
            "todo_update",
            "todo_toggle",
        }

        self.session_dir = Path(session_dir) if session_dir else None
        self.session: Session | None = None
        if resume and self.session_dir:
            sessions = Session.list_sessions(self.session_dir)
            if sessions:
                try:
                    self.session = Session.load(sessions[0]["session_id"], self.session_dir)
                    for t in self.session.turns:
                        self.history.append({"role": t.role, "content": t.content})
                    # 恢复时做文件系统对账：标记写入成功但磁盘缺失的文件给出提示
                    for note in reconcile_fs(self.session, self.workspace):
                        self.history.append({"role": "system", "content": note})
                except Exception:
                    self.session = None

        set_workspace(self.workspace)

    def _approver(self, approve):
        # 归一化为可调用：callable 直接使用；否则按布尔值自动放行/拒绝。
        # 防御 demo / --auto 等场景传入 True/False 而非函数，避免 'bool' object is not callable。
        if callable(approve):
            return approve
        if approve is None:
            return lambda prompt: self.auto_approve
        return lambda prompt: bool(approve)

    def _persist(self, user_message: str, final_content: str | None) -> None:
        # 仅做一次短期记忆记录（修正原重复 push）
        if final_content:
            self.memory.push_short("assistant", final_content)
        if self.session_dir:
            if self.session is None:
                self.session = Session()
            # 同步完整历史（含工具结果）：恢复后上下文连续，且 reconcile_fs 可校验落盘
            self.session.turns = [
                Turn(role=t["role"], content=t["content"])
                for t in self.history
                if t.get("role") in ("user", "assistant", "tool")
            ]
            try:
                self.session.save(self.session_dir)
            except Exception:
                pass

    def run(self, user_message: str, approve=None, stream: bool = False, ask=None):
        approver = self._approver(approve)
        self.repetition.reset()
        clear_default()  # 文件摘要按会话隔离
        self.memory.push_short("user", user_message)

        messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]
        if self.plan_mode.is_active:
            messages[0]["content"] += (
                "\n\n[PLAN MODE] 你正处于计划模式：只做探索与规划，"
                "不要调用任何写操作工具（如 write_file / patch_file / shell / todo_*）。"
                "把方案写入 Plan 文件即可。"
            )
        if self.skills:
            messages[0]["content"] += "\n\n" + render(self.skills)
        messages += self.history
        messages.append({"role": "user", "content": user_message})

        tools = get_tool_schemas()

        for step in range(self.max_iter):
            # 上下文预算管理：超出预算时折叠早期对话
            used = self.context.estimate_tokens_of(messages)
            messages, _ = self.context.summarize_if_needed(messages, used)

            if stream:
                final_result: ChatResult | None = None
                for ev in self.client.chat_stream(messages=messages, tools=tools):
                    if ev["type"] == "token":
                        yield {"type": "token", "content": ev["content"]}
                    elif ev["type"] == "reasoning":
                        yield {"type": "thinking", "content": ev["content"]}
                    elif ev["type"] == "done":
                        final_result = ev["result"]
                result = final_result
            else:
                result = self.client.chat(messages=messages, tools=tools)

            if result.reasoning_content:
                yield {"type": "thinking", "content": result.reasoning_content}

            if not result.tool_calls:
                yield {"type": "final", "content": result.content}
                self.history.append({"role": "user", "content": user_message})
                self.history.append({"role": "assistant", "content": result.content})
                self._persist(user_message, result.content)
                return

            assistant_msg = {"role": "assistant", "content": result.content or ""}
            assistant_msg["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.name,
                        "arguments": json.dumps(tc.arguments, ensure_ascii=False),
                    },
                }
                for tc in result.tool_calls
            ]
            messages.append(assistant_msg)

            for tc in result.tool_calls:
                yield {"type": "tool_call", "name": tc.name, "args": tc.arguments}
                if self.plan_mode.is_active and tc.name in self._MUTATING_TOOLS:
                    res = ToolResult(
                        "cancelled",
                        f"[计划模式] 当前为只读规划模式，已阻止写操作：{tc.name}",
                        error_type="cancelled",
                    )
                else:
                    res = run_tool(tc.name, tc.arguments, approver, ask=ask)
                out = res.content
                yield {
                    "type": "tool_result",
                    "name": tc.name,
                    "content": out,
                    "status": res.status,
                    "error_type": res.error_type,
                }
                messages.append(
                    {"role": "tool", "tool_call_id": tc.id, "content": out}
                )
                # 写入持久化历史（含工具结果），供 resume 时 reconcile_fs 校验落盘
                self.history.append(
                    {"role": "tool", "tool_call_id": tc.id, "content": out}
                )
                self.memory.push_short("tool", f"{tc.name}: {out[:200]}")

                # 工具重复调用守卫：疑似死循环则停止
                rep = self.repetition.check(tc.name, tc.arguments)
                if rep.triggered:
                    yield {"type": "stop", "content": rep.reason}
                    self._persist(user_message, None)
                    return

        yield {
            "type": "stop",
            "content": f"已达到单轮步数上限（{self.max_iter}），停止以避免死循环。",
        }
        self._persist(user_message, None)
