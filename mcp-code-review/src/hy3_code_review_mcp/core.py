from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Literal


Reasoning = Literal["no_think", "low", "high"]

DEFAULT_API_BASE = "http://127.0.0.1:8000/v1"
DEFAULT_MODEL = "hy3"
MAX_DIFF_CHARS = 80_000


def normalize_reasoning(reasoning: str | None) -> Reasoning:
    if reasoning in {"no_think", "low", "high"}:
        return reasoning
    return "no_think"


def truncate_text(text: str, max_chars: int = MAX_DIFF_CHARS) -> tuple[str, bool]:
    if max_chars <= 0:
        raise ValueError("max_chars must be positive")
    if len(text) <= max_chars:
        return text, False
    marker = "\n\n[content truncated to fit max_chars]\n"
    if max_chars <= len(marker):
        return marker[:max_chars], True
    return text[: max_chars - len(marker)] + marker, True


def _run_git(repo: Path, args: list[str]) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=repo,
        check=False,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if result.returncode != 0:
        message = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(message or f"git {' '.join(args)} failed")
    return result.stdout


def _resolve_git_root(repo_path: str) -> Path:
    repo = Path(repo_path).expanduser().resolve()
    if not repo.exists():
        raise FileNotFoundError(f"repo_path does not exist: {repo}")
    root = _run_git(repo, ["rev-parse", "--show-toplevel"]).strip()
    return Path(root)


def collect_git_diff(
    repo_path: str,
    base_ref: str | None = None,
    target_ref: str | None = None,
    staged: bool = False,
    max_chars: int = MAX_DIFF_CHARS,
) -> str:
    """Collect a git diff from a local repository for review."""
    root = _resolve_git_root(repo_path)
    if staged:
        args = ["diff", "--staged", "--"]
    elif base_ref and target_ref:
        args = ["diff", f"{base_ref}...{target_ref}", "--"]
    elif base_ref:
        args = ["diff", base_ref, "--"]
    else:
        args = ["diff", "--"]

    diff = _run_git(root, args)
    if not diff.strip():
        return "No diff found for the requested range."
    truncated, was_truncated = truncate_text(diff, max_chars=max_chars)
    if was_truncated:
        return truncated
    return diff


def _hy3_client():
    from openai import OpenAI

    return OpenAI(
        base_url=os.environ.get("HY3_API_BASE", DEFAULT_API_BASE),
        api_key=os.environ.get("HY3_API_KEY", "EMPTY"),
    )


def _dry_run_enabled() -> bool:
    return os.environ.get("HY3_DRY_RUN", "").lower() in {"1", "true", "yes", "on"}


def call_hy3(prompt: str, reasoning: str | None = "no_think") -> str:
    reasoning_mode = normalize_reasoning(reasoning)
    if _dry_run_enabled():
        preview, _ = truncate_text(prompt, max_chars=4_000)
        return f"[dry-run] Hy3 call skipped. reasoning={reasoning_mode}\n\n{preview}"

    response = _hy3_client().chat.completions.create(
        model=os.environ.get("HY3_MODEL", DEFAULT_MODEL),
        messages=[{"role": "user", "content": prompt}],
        temperature=float(os.environ.get("HY3_TEMPERATURE", "0.9")),
        top_p=float(os.environ.get("HY3_TOP_P", "1.0")),
        extra_body={"chat_template_kwargs": {"reasoning_effort": reasoning_mode}},
    )
    return response.choices[0].message.content or ""


def review_diff_with_hy3(
    diff: str,
    project_context: str = "",
    focus: str = "correctness, security, tests, maintainability",
    reasoning: str | None = "high",
) -> str:
    if not diff.strip() or diff.strip() == "No diff found for the requested range.":
        return "No reviewable diff was provided."

    trimmed_diff, was_truncated = truncate_text(diff)
    truncation_note = "The diff was truncated; call out that coverage is partial." if was_truncated else ""
    optional_note = f"{truncation_note}\n\n" if truncation_note else ""
    prompt = (
        "You are a senior code reviewer. Review the diff below for real defects and practical risks.\n\n"
        f"Review focus:\n{focus}\n\n"
        f"Project context:\n{project_context or 'No extra project context provided.'}\n\n"
        f"Diff:\n```diff\n{trimmed_diff}\n```\n\n"
        f"{optional_note}"
        "Return only actionable review output using this structure:\n"
        "1. Critical findings\n"
        "2. Important findings\n"
        "3. Minor findings\n"
        "4. Missing tests\n"
        "5. Suggested next patch\n\n"
        "For each finding, include the affected file or hunk when visible, why it matters, and a concrete fix.\n"
        "Do not invent line numbers that are not present in the diff."
    )
    return call_hy3(prompt, reasoning=reasoning)


def explain_review_finding(
    finding: str,
    diff_context: str = "",
    audience: str = "developer",
    reasoning: str | None = "no_think",
) -> str:
    if not finding.strip():
        return "No review finding was provided."

    prompt = (
        f"Explain the following code review finding for a {audience}.\n\n"
        f"Finding:\n{finding}\n\n"
        f"Relevant diff context:\n```diff\n{diff_context or 'No diff context provided.'}\n```\n\n"
        "Explain:\n"
        "- the likely bug or risk\n"
        "- how to verify it\n"
        "- the smallest reasonable fix\n\n"
        "Keep the answer concise and practical."
    )
    return call_hy3(prompt, reasoning=reasoning)


def generate_review_report(
    review_findings: str,
    diff_summary: str = "",
    project_context: str = "",
    reasoning: str | None = "low",
) -> str:
    if not review_findings.strip():
        return "No review findings were provided."

    prompt = (
        "Turn the code review notes into a clean Markdown report for a pull request author.\n\n"
        f"Project context:\n{project_context or 'No extra project context provided.'}\n\n"
        f"Diff summary:\n{diff_summary or 'No diff summary provided.'}\n\n"
        f"Review findings:\n{review_findings}\n\n"
        "Report format:\n"
        "# Review Summary\n"
        "## Blockers\n"
        "## Recommended Fixes\n"
        "## Test Gaps\n"
        "## Merge Readiness\n\n"
        "Be direct. Preserve uncertainty when evidence is incomplete."
    )
    return call_hy3(prompt, reasoning=reasoning)
