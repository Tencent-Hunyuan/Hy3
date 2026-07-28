"""Plan Mode：只读规划控制器。

进入计划模式后，agent 应只做「探索 + 产出方案」，
任何写操作（文件编辑、执行命令、改动待办）都会被拦截，
唯一允许写入的是 plan 文件本身。
"""
from __future__ import annotations

from pathlib import Path
from datetime import datetime, timezone


class PlanModeController:
    """管理计划模式的进入/退出与方案文件写入。"""

    def __init__(self, plan_dir: str = ".") -> None:
        self.plan_dir = Path(plan_dir)
        self.is_active = False
        self.topic = ""
        self.plan_path: Path | None = None

    def enter(self, topic: str) -> Path:
        self.is_active = True
        self.topic = topic
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in topic)[:50]
        self.plan_dir.mkdir(parents=True, exist_ok=True)
        self.plan_path = self.plan_dir / f"plan_{safe}_{ts}.md"
        self.plan_path.write_text(
            f"# Plan: {topic}\n\nCreated: {ts}\n\n## Steps\n\n",
            encoding="utf-8",
        )
        return self.plan_path

    def exit(self) -> None:
        self.is_active = False
        self.topic = ""
        self.plan_path = None

    def write_step(self, step: str) -> None:
        if self.plan_path:
            with open(self.plan_path, "a", encoding="utf-8") as f:
                f.write(f"- [ ] {step}\n")

    def append_content(self, heading: str, content: str) -> None:
        """计划模式下向方案文件追加一个章节（如题解 / 分析 / 步骤）。

        落盘内容即 agent 的最终回答，使 `/plan` 产出一份可保存、可复看的
        真实方案文档；其中的 `## Steps` 列表后续可被解析为 todo 规划。
        """
        if self.plan_path and content:
            with open(self.plan_path, "a", encoding="utf-8") as f:
                f.write(f"\n## {heading}\n\n")
                f.write(content.strip() + "\n")

    def get_plan_content(self) -> str:
        if self.plan_path and self.plan_path.exists():
            return self.plan_path.read_text(encoding="utf-8")
        return ""

    def is_write_allowed(self, path: str) -> bool:
        """计划模式下只允许写入 plan 文件本身。"""
        if not self.is_active:
            return True
        if self.plan_path:
            return Path(path).resolve() == self.plan_path.resolve()
        return False
