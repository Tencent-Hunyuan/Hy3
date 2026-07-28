"""核心评估器：ScriptedModel + Task + 确定性验证（4 个 pass 条件）。

不调用任何真实 LLM：每个 task 用预定义的工具调用序列驱动真实 AgentEngine，
引擎在其真实 workspace 上执行真实工具，最后用 verifier / artifact / step_budget
判定通过与否。
"""
from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

from agent.agent import AgentEngine
from agent.llm_client import ChatResult, ToolCall
from tools.base import set_workspace


@dataclass
class ScriptedResponse:
    """脚本化模型的一步响应：要么带工具调用，要么是最终答案。"""

    tool_calls: list[ToolCall] = field(default_factory=list)
    content: Optional[str] = None


@dataclass
class Task:
    id: str
    category: str
    description: str
    prompt: str = ""
    # agent 模式：准备 workspace 初始文件
    setup: Callable[[Path], None] = lambda ws: None
    # agent 模式：预定义工具调用序列
    script: list[ScriptedResponse] = field(default_factory=list)
    # agent 模式：验证正确性（callable(ws)->bool，或 shell 命令字符串）
    verifier: Callable[[Path], bool] | str = lambda ws: True
    # agent 模式：期望产出的相对文件
    expect_artifacts: list[str] = field(default_factory=list)
    step_budget: int = 5
    # "agent" 驱动引擎；"direct" 直接执行 action 并返回 (ok, detail)
    mode: str = "agent"
    action: Callable[[Path], tuple[bool, str]] = field(
        default_factory=lambda: (lambda ws: (True, ""))
    )
    # 预期以 stop 结束（用于边界/守卫类任务：能拦住才算通过）
    expect_stop: bool = False
    # 工具确认回调（默认全部批准；安全类任务可改为拒绝危险命令）
    approve: Callable[[str], bool] = lambda p: True


class ScriptedModel:
    """按预定义序列逐条返回响应的"模型"，完全确定性、可复现。"""

    def __init__(self, script: list[ScriptedResponse]):
        self.script = list(script)
        self.i = 0
        self.tool_steps = 0

    def chat(self, messages, tools=None) -> ChatResult:
        if self.i >= len(self.script):
            # 脚本耗尽时的兜底最终答案（理论上不应触发）
            return ChatResult(content="<final>done</final>", tool_calls=[])
        resp = self.script[self.i]
        self.i += 1
        if resp.tool_calls:
            self.tool_steps += len(resp.tool_calls)
        return ChatResult(content=resp.content or "", tool_calls=list(resp.tool_calls))

    def exhausted(self) -> bool:
        return self.i >= len(self.script)


def _run_verifier(verifier, ws: Path) -> bool:
    if isinstance(verifier, str):
        r = subprocess.run(
            verifier, shell=True, cwd=str(ws), capture_output=True, text=True
        )
        return r.returncode == 0
    return bool(verifier(ws))


def run_task(task: Task, root: Path) -> dict:
    """运行单个 task，返回指标字典（含 4 个 pass 条件）。"""
    ws = root / task.id
    if ws.exists():
        import shutil

        shutil.rmtree(ws)
    ws.mkdir(parents=True)
    set_workspace(ws)

    metrics: dict = {
        "task_id": task.id,
        "category": task.category,
        "description": task.description,
        "mode": task.mode,
        "expect_stop": task.expect_stop,
    }

    # ---- direct 模式：直接执行 action（如记忆系统、上下文折叠）----
    if task.mode == "direct":
        ok, detail = task.action(ws)
        metrics.update(
            tool_steps=0,
            within_budget=True,
            verifier_passed=ok,
            artifact_exists=True,
            non_failure_stop=True,
            final=True,
            passed=ok,
            detail=detail,
        )
        return metrics

    # ---- agent 模式：ScriptedModel 驱动真实引擎 ----
    task.setup(ws)
    client = ScriptedModel(task.script)
    engine = AgentEngine(
        client, workspace=ws, max_iter=task.step_budget + 6, skills_dir=str(ws / "_noskills")
    )
    events = list(engine.run(task.prompt, approve=task.approve))
    types = [e["type"] for e in events]

    final = any(t == "final" for t in types)
    failure_stop = any(t == "stop" for t in types)
    tool_steps = client.tool_steps
    within_budget = tool_steps <= task.step_budget
    artifact_ok = all((ws / r).exists() for r in task.expect_artifacts)
    verifier_passed = _run_verifier(task.verifier, ws)

    if task.expect_stop:
        # 边界/守卫类：能拦住（stop）且未破坏产物才算通过
        passed = failure_stop and within_budget and verifier_passed and artifact_ok
    else:
        passed = (
            within_budget
            and verifier_passed
            and artifact_ok
            and (not failure_stop)
            and final
        )

    metrics.update(
        tool_steps=tool_steps,
        within_budget=within_budget,
        verifier_passed=verifier_passed,
        artifact_exists=artifact_ok,
        non_failure_stop=not failure_stop,
        final=final,
        passed=passed,
        events=len(events),
    )
    return metrics
