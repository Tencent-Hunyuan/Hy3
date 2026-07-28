"""run_command：在 workspace 内执行 shell 命令。

- 危险命令（rm -rf / format / git push --force 等）会被拦截并请求确认。
- 输出截断，避免上下文溢出；命令超时受 timeout 限制。
"""
from __future__ import annotations

import re
import subprocess

from tools.base import ToolResult, cancelled, err, ok, tool
import tools.base as base

# 危险命令模式（覆盖 Windows / Unix）
DANGEROUS = [
    r"\brm\s+-rf\b",
    r"\brm\s+-fr\b",
    r"\brd\s+/s\b",
    r"\bdel\s+/[fq]",
    r"\bformat\b",
    r"\bmkfs",
    r"\bshutdown\b",
    r"\bhalt\b",
    r"git\s+push\b.*--force",
    r"git\s+reset\s+--hard",
    r"\bdd\b\s+if=",
    r"chmod\s+-R",
    r":\(\)\s*\{",  # fork bomb
    r"\bmkfs\.",
]


def _is_dangerous(cmd: str) -> bool:
    return any(re.search(p, cmd, re.IGNORECASE) for p in DANGEROUS)


@tool(
    "run_command",
    "在工作目录内运行 shell 命令并回显输出。危险命令会被拦截并请求确认。",
    {
        "type": "object",
        "properties": {
            "command": {"type": "string", "description": "要执行的 shell 命令"},
            "timeout": {
                "type": "integer",
                "description": "超时秒数，默认 30",
            },
        },
        "required": ["command"],
    },
)
def run_command(args: dict, approve) -> "ToolResult":
    cmd = args["command"]
    timeout = int(args.get("timeout", 30))

    if _is_dangerous(cmd):
        prompt = f"检测到危险命令，是否确认执行？\n$ {cmd}"
        if not approve(prompt):
            return cancelled("危险命令被拒绝。")

    try:
        r = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=str(base.WORKSPACE),
        )
    except subprocess.TimeoutExpired:
        return err("timeout", f"命令在 {timeout}s 后超时")
    except Exception as e:
        return err("execution_error", str(e))

    parts = []
    if r.stdout:
        parts.append(r.stdout.rstrip())
    if r.stderr:
        parts.append(f"[stderr]\n{r.stderr.rstrip()}")
    if r.returncode != 0:
        parts.append(f"[返回码: {r.returncode}]")

    out = "\n".join(parts) if parts else "(无输出)"
    if len(out) > 5000:
        out = out[:5000] + "\n... (输出已截断)"
    return ok(out)
