"""Collect in-project context for reviewed Git diffs."""

from __future__ import annotations

import ast
import os
import subprocess
from pathlib import Path

from hy3_dev_mcp.features.code_change_review.git_diff import GitDiffReader
from hy3_dev_mcp.features.code_change_review.redaction import redacted_text
from hy3_dev_mcp.features.code_change_review.schemas import (
    ChangedFile,
    FileReviewContext,
    RelatedContext,
    ReviewRequest,
)

class ReviewContextCollector:
    """Read necessary changed-file, caller, config, and test context."""

    def __init__(self, git_reader: GitDiffReader | None = None) -> None:
        self._git_reader = git_reader or GitDiffReader()

    def collect(
        self,
        root: Path,
        request: ReviewRequest,
        changed_files: tuple[ChangedFile, ...],
    ) -> tuple[tuple[FileReviewContext, ...], tuple[RelatedContext, ...], tuple[str, ...]]:
        file_contexts = tuple(
            self._file_context(root, request, changed_file)
            for changed_file in changed_files
        )
        related_contexts = self._related_context(
            root,
            request,
            changed_files,
            file_contexts,
        )
        risk_signals = self._risk_signals(changed_files, file_contexts, related_contexts)
        return file_contexts, related_contexts, risk_signals

    def _file_context(
        self,
        root: Path,
        request: ReviewRequest,
        changed_file: ChangedFile,
    ) -> FileReviewContext:
        content = self._git_reader.content_for_changed_file(root, request, changed_file)
        before = content.before
        after = content.after
        return FileReviewContext(
            path=changed_file.path,
            status=changed_file.status,
            before_excerpt=redacted_text(before),
            after_excerpt=redacted_text(after),
            symbols=_python_symbols(after or before, changed_file.path),
            notes=self._file_notes(changed_file, before, after),
        )

    def _related_context(
        self,
        root: Path,
        request: ReviewRequest,
        changed_files: tuple[ChangedFile, ...],
        file_contexts: tuple[FileReviewContext, ...],
    ) -> tuple[RelatedContext, ...]:
        changed_paths = {file.path for file in changed_files}
        symbol_names = {
            symbol.split("(", 1)[0].rsplit(".", 1)[-1]
            for context in file_contexts
            for symbol in context.symbols
        }
        related: list[RelatedContext] = []
        available_paths = set(self._git_reader.reviewable_paths(root, request))
        for relative in _candidate_related_paths(
            root,
            available_paths,
            request,
            changed_files,
            symbol_names,
        ):
            if relative in changed_paths:
                continue
            text = self._read_review_file(root, request, relative)
            if not text:
                continue
            reason = _related_reason(relative, text, symbol_names, changed_files)
            if not reason:
                continue
            related.append(
                RelatedContext(
                    path=relative,
                    reason=reason,
                    excerpt=_focused_excerpt(text, symbol_names),
                )
            )
        return tuple(related)

    def _read_review_file(
        self,
        root: Path,
        request: ReviewRequest,
        relative: str,
    ) -> str:
        try:
            return redacted_text(
                self._git_reader.content_for_review_path(root, request, relative)
            )
        except (UnicodeDecodeError, ValueError):
            return ""

    def _risk_signals(
        self,
        changed_files: tuple[ChangedFile, ...],
        file_contexts: tuple[FileReviewContext, ...],
        related_contexts: tuple[RelatedContext, ...],
    ) -> tuple[str, ...]:
        signals: list[str] = []
        if any(file.is_config for file in changed_files):
            signals.append("本次 diff 修改了配置或项目元数据，需要检查兼容性。")
        if any(file.is_data for file in changed_files):
            signals.append("本次 diff 修改了数据格式文件，需要检查字段和格式兼容性。")
        if any(file.is_python for file in changed_files) and not any(
            file.is_test for file in changed_files
        ):
            signals.append("本次 diff 修改 Python 业务代码，但没有测试文件改动。")
        if sum(file.additions + file.deletions for file in changed_files) > 400:
            signals.append("本次 diff 行数较大，可能包含无关重写或格式化改动。")
        if any(file.status == "deleted" for file in changed_files):
            signals.append("本次 diff 删除了文件，需要检查调用方和兼容性。")
        if any("dangerous_shell" in note for context in file_contexts for note in context.notes):
            signals.append("本次 diff 出现 shell、删除、安装或外部进程相关代码。")
        if any(context.reason.startswith("caller") for context in related_contexts):
            signals.append("已读取项目内调用方上下文，需要检查行为变更是否破坏调用约定。")
        return tuple(dict.fromkeys(signals))

    def _file_notes(
        self,
        changed_file: ChangedFile,
        before: str,
        after: str,
    ) -> tuple[str, ...]:
        notes: list[str] = []
        if changed_file.old_path:
            notes.append(f"renamed_from:{changed_file.old_path}")
        if changed_file.is_config:
            notes.append("config_or_metadata_changed")
        if changed_file.is_data:
            notes.append("data_format_file_changed")
        text = "\n".join([before, after]).lower()
        if any(
            token in text
            for token in (
                "subprocess",
                "os.system",
                "shell=true",
                "rm ",
                "del ",
                "pip install",
                "uv pip",
            )
        ):
            notes.append("dangerous_shell_or_process_related_change")
        if any(token in text for token in ("password", "secret", "api_key", "token")):
            notes.append("sensitive_word_present_after_redaction")
        return tuple(notes)


def _candidate_related_paths(
    root: Path,
    available_paths: set[str],
    request: ReviewRequest,
    changed_files: tuple[ChangedFile, ...],
    symbol_names: set[str],
) -> tuple[str, ...]:
    """Find likely related files without reading every tracked file body."""
    terms = {
        term.strip()
        for term in (
            *symbol_names,
            *(Path(changed_file.path).stem for changed_file in changed_files),
        )
        if len(term.strip()) >= 3
    }
    candidates: set[str] = set()
    if terms:
        command = [
            "git",
            "-C",
            os.fspath(root),
            "grep",
            "-l",
            "-I",
            "-F",
        ]
        if request.review_scope == "staged":
            command.append("--cached")
        command.extend(
            item
            for term in sorted(terms)
            for item in ("-e", term)
        )
        if request.review_scope == "commit_range":
            command.append(request.head_ref or "HEAD")
        command.append("--")
        result = subprocess.run(
            command,
            stdin=subprocess.DEVNULL,
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            env=_non_interactive_git_environment(),
        )
        if result.returncode in {0, 1}:
            candidates.update(
                line.strip().replace("\\", "/")
                for line in result.stdout.splitlines()
                if line.strip()
            )
        else:
            candidates.update(available_paths)

    if request.review_scope == "uncommitted":
        candidates.update(
            relative
            for relative in available_paths
            if relative not in _tracked_paths(root)
        )

    return tuple(
        relative
        for relative in sorted(candidates)
        if relative in available_paths
    )


def _tracked_paths(root: Path) -> set[str]:
    result = subprocess.run(
        ["git", "-C", os.fspath(root), "ls-files", "--cached"],
        stdin=subprocess.DEVNULL,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
        env=_non_interactive_git_environment(),
    )
    if result.returncode != 0:
        return set()
    return {
        line.strip().replace("\\", "/")
        for line in result.stdout.splitlines()
        if line.strip()
    }


def _related_reason(
    relative: str,
    text: str,
    symbol_names: set[str],
    changed_files: tuple[ChangedFile, ...],
) -> str | None:
    if any(name and name in text for name in symbol_names):
        return "caller_or_symbol_reference"
    if relative.startswith("tests/") or "/tests/" in relative.replace("\\", "/"):
        changed_stems = {Path(file.path).stem for file in changed_files}
        if any(stem in text for stem in changed_stems):
            return "related_test_context"
    if Path(relative).suffix.lower() in {".json", ".yaml", ".yml", ".toml"}:
        if any(file.is_config for file in changed_files):
            return "related_config_context"
    return None


def _python_symbols(text: str, path: str) -> tuple[str, ...]:
    if not path.endswith(".py") or not text.strip():
        return ()
    try:
        tree = ast.parse(text, filename=path)
    except SyntaxError:
        return ()
    symbols: list[str] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            symbols.append(f"{path}.{node.name}")
        if isinstance(node, ast.ClassDef):
            for member in node.body:
                if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    symbols.append(f"{path}.{node.name}.{member.name}")
    return tuple(symbols[:50])


def _focused_excerpt(text: str, symbol_names: set[str]) -> str:
    if not symbol_names:
        return redacted_text(text)

    lines = text.splitlines()
    selected_indexes: set[int] = set()
    for index, line in enumerate(lines):
        if any(name and name in line for name in symbol_names):
            selected_indexes.update(range(max(0, index - 3), min(len(lines), index + 4)))
    if not selected_indexes:
        return redacted_text(text)

    excerpts: list[str] = []
    previous_index = -2
    for index in sorted(selected_indexes):
        if index > previous_index + 1:
            excerpts.append("")
        excerpts.append(lines[index])
        previous_index = index
    return redacted_text("\n".join(excerpts))


def _relative(root: Path, path: Path) -> str:
    return str(path.relative_to(root)).replace("\\", "/")


def _non_interactive_git_environment() -> dict[str, str]:
    environment = os.environ.copy()
    environment.update(
        {
            "GCM_INTERACTIVE": "Never",
            "GIT_PAGER": "cat",
            "GIT_TERMINAL_PROMPT": "0",
            "PAGER": "cat",
        }
    )
    return environment
