"""CLI REPL：rich 渲染工具过程与 diff 确认，支持 / 命令。"""
from __future__ import annotations

import argparse
import sys

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.rule import Rule
from rich.markdown import Markdown
from rich.text import Text

from agent.agent import AgentEngine
from agent.config import Config
from agent.llm_client import LLMClient

console = Console()

# 统一配色主题
T_PRIMARY = "cyan"
T_ACCENT = "bright_blue"
T_TOOL = "blue"
T_OK = "green"
T_WARN = "yellow"
T_ERR = "red"
T_MUTED = "dim"

_LOGO = """\
██   ██ ██   ██ ███████
██   ██ ██   ██      ██
███████  █████   █████
██   ██    ██        ██
██   ██    ██     ███████"""


def main() -> None:
    """供 `python -m agent.cli` 直接启动的入口（参数与 main.py 一致）。"""
    p = argparse.ArgumentParser(
        description="Hy3 Coding Agent —— 本地 CLI 编程助手（OpenAI 兼容 API 驱动）"
    )
    p.add_argument("--workspace", default=None, help="工作目录（相对或绝对）")
    p.add_argument("--max-iter", type=int, default=None, help="单轮最大工具步数")
    p.add_argument("--model", default=None, help="模型名，如 hy3")
    p.add_argument("--base-url", default=None, help="OpenAI 兼容 API 地址")
    p.add_argument("--api-key", default=None, help="API Key")
    p.add_argument("--reasoning-effort", default=None, help="推理强度 no_think/low/high")
    p.add_argument("--auto", action="store_true", help="自动批准文件写入与危险命令")
    p.add_argument("--version", action="store_true", help="显示版本并退出")
    args = p.parse_args()

    if args.version:
        print("hy3-coding-agent 0.1.0")
        return

    overrides = {}
    if args.workspace:
        overrides["workspace"] = args.workspace
    if args.max_iter is not None:
        overrides["max_iter"] = args.max_iter
    if args.model:
        overrides["model"] = args.model
    if args.base_url:
        overrides["base_url"] = args.base_url
    if args.api_key:
        overrides["api_key"] = args.api_key
    if args.reasoning_effort:
        overrides["reasoning_effort"] = args.reasoning_effort
    overrides["auto_approve"] = args.auto

    try:
        config = Config.load(**overrides)
    except ValueError as e:
        print(f"配置错误: {e}", file=sys.stderr)
        sys.exit(1)

    start(config)


def _make_approver(status_holder: dict) -> callable:
    def approver(prompt: str) -> bool:
        # 关键：先停掉旋转器，否则 Live 实时动画会盖住下面的确认提问并吞掉键盘输入。
        if status_holder.get("ref") is not None:
            status_holder["ref"].stop()
            status_holder["ref"] = None
        console.print(
            Panel(
                prompt + "\n\n[yellow]请输入 [bold]y[/bold] 后按回车【允许执行】，"
                "或输入 [bold]n[/bold] 后按回车【拒绝】。[/yellow]",
                title="[yellow]⚠ 需要你确认（写文件操作）[/yellow]",
                border_style="yellow",
            )
        )
        ans = Prompt.ask(
            "[yellow]>>> 你的选择（y / n，默认 n）：[/yellow]",
            choices=["y", "n"],
            default="n",
        )
        return ans == "y"

    return approver


def _make_asker(status_holder: dict) -> callable:
    def asker(question: str, options: list) -> str:
        # 与 approver 同理：先停旋转器，避免实时动画吞掉键盘输入。
        if status_holder.get("ref") is not None:
            status_holder["ref"].stop()
            status_holder["ref"] = None
        opts = list(options)
        letters = [chr(ord("a") + i) for i in range(len(opts))]
        body = question + "\n\n"
        for i, opt in enumerate(opts):
            body += f"  [bold cyan]{i + 1}[/bold cyan]. {opt}\n"
        body += (
            "\n[dim]请输入编号（1/2/…）或对应字母（"
            + "/".join(letters)
            + "）后回车，默认 1。[/dim]"
        )
        console.print(
            Panel(body, title="[cyan]❓ 请选择[/cyan]", border_style="cyan")
        )
        ans = Prompt.ask(
            "[cyan]>>> 你的选择：[/cyan]",
            choices=[str(i + 1) for i in range(len(opts))] + letters,
            default="1",
        ).lower()
        if ans in letters:
            idx = letters.index(ans)
        else:
            idx = int(ans) - 1
        return str(opts[idx])

    return asker


def _print_banner(config: Config) -> None:
    console.print()
    console.print(Text(_LOGO, style=f"bold {T_PRIMARY}"), justify="center")
    console.print(Text("Coding Agent", style=f"bold {T_ACCENT}"), justify="center")
    console.print()

    info = (
        f"[dim]model    [/dim] [white]{config.display_model}[/white]\n"
        f"[dim]provider [/dim] [white]{config.provider}[/white]\n"
        f"[dim]workspace[/dim] [white]{config.workspace}[/white]\n"
        f"[dim]max_iter [/dim] [white]{config.max_iter}[/white]    "
        f"[dim]auto[/dim] [white]{'on' if config.auto_approve else 'off'}[/white]"
    )
    console.print(Panel(
        Text.from_markup(info),
        border_style=T_ACCENT,
        padding=(1, 2),
    ))
    console.print(
        f"[dim]输入请求开始；命令：[/dim] "
        f"[{T_PRIMARY}]/help[/{T_PRIMARY}] [{T_PRIMARY}]/clear[/{T_PRIMARY}] "
        f"[{T_PRIMARY}]/plan[/{T_PRIMARY}] [{T_PRIMARY}]/plan-exit[/{T_PRIMARY}] "
        f"[{T_PRIMARY}]/stream[/{T_PRIMARY}] [{T_PRIMARY}]/exit[/{T_PRIMARY}]\n"
    )


def start(config: Config) -> None:
    try:
        client = LLMClient(
            base_url=config.base_url,
            api_key=config.api_key,
            model=config.model,
            reasoning_effort=config.reasoning_effort,
            provider=config.provider,
        )
    except Exception as e:
        console.print(f"[red]初始化客户端失败: {e}[/red]")
        sys.exit(1)

    engine = AgentEngine(
        client=client,
        workspace=config.workspace,
        max_iter=config.max_iter,
        auto_approve=config.auto_approve,
        skills_dir=config.skills_dir,
    )

    stream_enabled = False

    _print_banner(config)

    # status_holder 在旋转器与确认提示之间共享：确认前必须先停旋转器，否则输入被吞。
    status_holder: dict = {"ref": None}
    approver = _make_approver(status_holder)
    # --auto 模式不弹交互选择框，ask_user 带 options 时默认选首项；
    # 普通交互模式提供 asker，实现真正的 A/B/C 多选。
    asker = None if config.auto_approve else _make_asker(status_holder)

    def _process(prompt: str) -> None:
        """运行引擎并把事件渲染到终端（/thinking/token/tool/final）。"""
        console.print(Rule(title=Text(prompt[:60], style=T_MUTED), style=T_ACCENT))
        status_holder["ref"] = None
        final_parts: list[str] = []
        try:
            for ev in engine.run(prompt, approve=approver, ask=asker, stream=stream_enabled):
                if ev["type"] == "thinking":
                    snippet = ev["content"][:300]
                    console.print(Text("思考：" + snippet, style=f"{T_MUTED} italic"))
                elif ev["type"] == "token":
                    console.print(ev["content"], end="")
                elif ev["type"] == "tool_call":
                    # 折叠：启动旋转器，执行期间不展开参数
                    if status_holder["ref"] is not None:
                        status_holder["ref"].stop()
                    status_holder["ref"] = console.status(
                        f"[{T_TOOL}]调用 {ev['name']} …[/{T_TOOL}]", spinner="dots"
                    )
                    status_holder["ref"].start()
                    continue
                elif ev["type"] == "tool_result":
                    if status_holder["ref"] is not None:
                        status_holder["ref"].stop()
                        status_holder["ref"] = None
                    ok = ev.get("status") in (None, "ok", "success")
                    tag = f"[{T_OK}]完成[/{T_OK}]" if ok else f"[{T_ERR}]错误[/{T_ERR}]"
                    content = ev["content"] or ""
                    preview = content[:200].replace("\n", " ")
                    if len(content) > 200:
                        preview += " …"
                    title = (
                        f"[bold {T_TOOL}]{ev['name']}[/bold {T_TOOL}]  {tag}"
                    )
                    console.print(Panel(
                        Text(preview, style=T_MUTED),
                        title=title,
                        border_style=T_TOOL if ok else T_ERR,
                        expand=False,
                        padding=(0, 1),
                    ))
                elif ev["type"] == "final":
                    if status_holder["ref"] is not None:
                        status_holder["ref"].stop()
                        status_holder["ref"] = None
                    final_parts.append(ev["content"])
                    console.print()
                    console.print(Panel(
                        Markdown(ev["content"]),
                        title=f"[bold {T_OK}]Agent[/bold {T_OK}]",
                        border_style=T_OK,
                        padding=(1, 2),
                    ))
                elif ev["type"] == "stop":
                    if status_holder["ref"] is not None:
                        status_holder["ref"].stop()
                        status_holder["ref"] = None
                    console.print(Rule(title=ev["content"], style=T_WARN))
        finally:
            if status_holder["ref"] is not None:
                status_holder["ref"].stop()
        # 计划模式下，把本轮最终分析落盘，形成可保存的真实方案文档
        # （为后续把 `## Steps` 拆成 todo 规划做准备）。
        if engine.plan_mode.is_active and final_parts:
            engine.plan_mode.append_content("方案", "\n\n".join(final_parts))
            console.print(
                f"[dim]方案已保存到 {engine.plan_mode.plan_path}；"
                "退出计划模式后可将其中的步骤拆为 todo 规划。[/dim]"
            )
        console.print()

    while True:
        try:
            user = Prompt.ask("[bold cyan]> You[/bold cyan]")
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]再见！[/dim]")
            break

        user = user.strip()
        if not user:
            continue
        low = user.lower()

        if low in ("/exit", "/quit", "/q"):
            console.print("[dim]再见！[/dim]")
            break
        if low == "/help":
            help_text = (
                "[cyan]/help[/cyan]        显示本帮助\n"
                "[cyan]/clear[/cyan]       清空对话历史\n"
                "[cyan]/plan <主题>[/cyan] 进入只读计划模式并立即分析主题（写操作被拦截）\n"
                "[cyan]/plan-exit[/cyan]   退出计划模式\n"
                "[cyan]/stream on|off[/cyan] 开关流式输出\n"
                "[cyan]/exit[/cyan]        退出"
            )
            console.print(Panel(
                Text.from_markup(help_text),
                title="[bold]可用命令[/bold]",
                border_style="bright_blue",
                expand=False,
                padding=(1, 2),
            ))
            continue
        if low == "/clear":
            engine.history.clear()
            console.print("[yellow]对话历史已清空。[/yellow]")
            continue
        if low == "/plan-exit":
            engine.plan_mode.exit()
            console.print("[yellow]退出计划模式。[/yellow]")
            continue
        if low.startswith("/plan"):
            topic = user[5:].strip() or "未命名任务"
            engine.plan_mode.enter(topic)
            console.print(
                Panel(
                    "[yellow]已进入只读计划模式，写操作将被拦截。下面直接为你分析该主题。[/yellow]",
                    title=f"[bold yellow]计划模式：{topic}[/bold yellow]",
                    border_style="yellow",
                    expand=False,
                    padding=(0, 1),
                )
            )
            # 进入计划模式后，自动把主题作为首轮请求发给引擎，
            # 这样 `/plan LeetCode第一题思路` 会立刻返回方案，无需再重复输入。
            _process(topic)
            continue
        if low.startswith("/stream"):
            arg = user.split(maxsplit=1)[1].strip() if " " in user else ""
            if arg in ("on", "off"):
                stream_enabled = arg == "on"
                console.print(
                    f"[yellow]流式输出：{'开' if stream_enabled else '关'}[/yellow]"
                )
            else:
                console.print("用法：/stream on|off")
            continue

        # 普通请求：直接交给引擎处理（读/写工具照常执行）。
        _process(user)


if __name__ == "__main__":
    main()
