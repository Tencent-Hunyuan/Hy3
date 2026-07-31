"""DeepScholar CLI.

Usage:
  python -m deepscholar.cli research "your question" [--config config.yaml] [--yes]
  python -m deepscholar.cli resume runs/<run-dir>          # continue an interrupted run
  python -m deepscholar.cli status runs/<run-dir>          # show stage status
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import yaml
from rich.console import Console
from rich.panel import Panel

from .llm import LLMClient, LLMConfig
from .stages import stage_clarify, stage_plan, stage_search, stage_verify, stage_write
from .workspace import STAGES, Workspace

console = Console()


def load_config(path: str) -> dict:
    p = Path(path)
    if not p.exists():
        console.print(f"[red]Config not found:[/] {path}")
        sys.exit(1)
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def build_llm(cfg: dict) -> LLMClient:
    llm_cfg = cfg.get("llm", {})
    return LLMClient(
        LLMConfig(
            base_url=os.environ.get("HY3_BASE_URL") or llm_cfg.get("base_url", "https://api.hunyuan.cloud.tencent.com/v1"),
            api_key=os.environ.get("HY3_API_KEY") or llm_cfg.get("api_key", "EMPTY"),
            model=os.environ.get("HY3_MODEL") or llm_cfg.get("model", "hunyuan-turbos-latest"),
            temperature=llm_cfg.get("temperature", 0.9),
            top_p=llm_cfg.get("top_p", 1.0),
            reasoning_effort=llm_cfg.get("reasoning_effort", {}),
        )
    )


def run_pipeline(ws: Workspace, cfg: dict, question: str, interactive: bool) -> None:
    llm = build_llm(cfg)
    search_cfg = cfg.get("search", {})
    report_cfg = cfg.get("report", {})

    try:
        if ws.stage_status("clarify") != "done":
            console.rule("[bold]Stage 1/5 · Clarify")
            stage_clarify(ws, llm, question, interactive=interactive)
        if ws.stage_status("plan") != "done":
            console.rule("[bold]Stage 2/5 · Plan")
            stage_plan(ws, llm, max_sections=report_cfg.get("max_sections", 8))
        if ws.stage_status("search") != "done":
            console.rule("[bold]Stage 3/5 · Search")
            stage_search(ws, llm, search_cfg)
        if ws.stage_status("write") != "done":
            console.rule("[bold]Stage 4/5 · Write")
            stage_write(ws, llm)
        if ws.stage_status("verify") != "done":
            console.rule("[bold]Stage 5/5 · Verify")
            audit = stage_verify(ws, llm)
            console.print(f"Audit verdict: [bold]{audit.get('verdict')}[/]")
    finally:
        ws.record_usage(llm.usage)
        ws.refresh_readme()

    report = ws.dir / "report" / "report.md"
    console.print(
        Panel.fit(
            f"Run directory: [bold]{ws.dir}[/]\n"
            f"Report:        [bold]{report}[/]\n"
            f"Audit:         [bold]{ws.dir / 'audit' / 'audit.md'}[/]\n"
            f"LLM usage:     {llm.usage}",
            title="DeepScholar — done",
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(prog="deepscholar")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_res = sub.add_parser("research", help="run a new deep-research task")
    p_res.add_argument("question")
    p_res.add_argument("--config", default="config.yaml")
    p_res.add_argument("--yes", action="store_true", help="accept all recommended clarifications (non-interactive)")

    p_resume = sub.add_parser("resume", help="resume an interrupted run")
    p_resume.add_argument("run_dir")
    p_resume.add_argument("--config", default="config.yaml")

    p_status = sub.add_parser("status", help="show stage status of a run")
    p_status.add_argument("run_dir")

    args = parser.parse_args()

    if args.cmd == "research":
        cfg = load_config(args.config)
        root = Path(cfg.get("workspace", {}).get("root", "runs"))
        ws = Workspace(root, args.question)
        console.print(f"Workspace: [bold]{ws.dir}[/]")
        run_pipeline(ws, cfg, args.question, interactive=not args.yes)

    elif args.cmd == "resume":
        cfg = load_config(args.config)
        ws = Workspace(Path("."), "", resume_dir=Path(args.run_dir))
        question = ws.manifest()["question"]
        console.print(f"Resuming: [bold]{ws.dir}[/] — {question}")
        run_pipeline(ws, cfg, question, interactive=False)

    elif args.cmd == "status":
        ws = Workspace(Path("."), "", resume_dir=Path(args.run_dir))
        m = ws.manifest()
        console.print(f"[bold]{m['question']}[/]")
        for s in STAGES:
            st = m["stages"][s]
            color = {"done": "green", "running": "yellow", "pending": "dim"}.get(st["status"], "red")
            console.print(f"  {s:8s} [{color}]{st['status']}[/]")
        if m.get("usage"):
            console.print(f"  usage: {m['usage']}")


if __name__ == "__main__":
    main()
