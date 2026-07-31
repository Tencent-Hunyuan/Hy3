"""Data models for the code-change review tool."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import PurePath
from typing import Literal

ReviewScope = Literal["uncommitted", "staged", "commit_range"]
ReviewStatus = Literal[
    "reviewed",
    "no_changes",
    "read_only_violation",
]
FindingSeverity = Literal["阻塞", "重要", "一般", "建议"]
ChangedFileStatus = Literal["added", "modified", "deleted", "renamed", "copied"]
CheckStatus = Literal["success", "failed", "timeout"]


class ReviewInputError(ValueError):
    """Raised when a code review request is invalid."""


@dataclass(frozen=True)
class ReviewRequest:
    """One MCP invocation for reviewing an existing Git diff."""

    project_path: str = ""
    request: str = ""
    review_scope: ReviewScope = "uncommitted"
    base_ref: str | None = None
    head_ref: str | None = None
    check_commands: tuple[tuple[str, ...], ...] = ()
    confirm_check_commands: bool = False
    check_timeout_seconds: float = 60.0

    def __post_init__(self) -> None:
        if self.review_scope not in {"uncommitted", "staged", "commit_range"}:
            raise ReviewInputError(
                "review_scope must be uncommitted, staged, or commit_range."
            )
        if self.review_scope == "commit_range":
            if not self.base_ref or not self.head_ref:
                raise ReviewInputError(
                    "base_ref and head_ref are required for commit_range review."
                )
            _validate_git_ref(self.base_ref, "base_ref")
            _validate_git_ref(self.head_ref, "head_ref")
        elif self.base_ref or self.head_ref:
            raise ReviewInputError(
                "base_ref and head_ref can only be used with commit_range review."
            )
        if self.check_commands and not self.confirm_check_commands:
            raise ReviewInputError(
                "check_commands require confirm_check_commands to be true."
            )
        for command in self.check_commands:
            if not command or any(not item.strip() for item in command):
                raise ReviewInputError(
                    "each check command must contain an executable and arguments."
                )
        if self.check_timeout_seconds <= 0 or self.check_timeout_seconds > 300:
            raise ReviewInputError(
                "check_timeout_seconds must be greater than 0 and at most 300."
            )


@dataclass(frozen=True)
class ChangedFile:
    """One file touched by the reviewed Git diff."""

    path: str
    status: ChangedFileStatus
    old_path: str | None = None
    additions: int = 0
    deletions: int = 0
    is_python: bool = False
    is_test: bool = False
    is_config: bool = False
    is_data: bool = False
    is_sensitive: bool = False

    def to_dict(self) -> dict[str, object]:
        return {
            "path": self.path,
            "old_path": self.old_path,
            "status": self.status,
            "additions": self.additions,
            "deletions": self.deletions,
            "is_python": self.is_python,
            "is_test": self.is_test,
            "is_config": self.is_config,
            "is_data": self.is_data,
            "is_sensitive": self.is_sensitive,
        }


@dataclass(frozen=True)
class FileReviewContext:
    """Redacted before/after context for one changed file."""

    path: str
    status: ChangedFileStatus
    before_excerpt: str
    after_excerpt: str
    symbols: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()

    def to_prompt_payload(self) -> dict[str, object]:
        return {
            "path": self.path,
            "status": self.status,
            "before_excerpt": self.before_excerpt,
            "after_excerpt": self.after_excerpt,
            "symbols": list(self.symbols),
            "notes": list(self.notes),
        }


@dataclass(frozen=True)
class RelatedContext:
    """Redacted in-project context related to the changed diff."""

    path: str
    reason: str
    excerpt: str

    def to_prompt_payload(self) -> dict[str, object]:
        return {
            "path": self.path,
            "reason": self.reason,
            "excerpt": self.excerpt,
        }


@dataclass(frozen=True)
class CheckResult:
    """Result of one user-confirmed read-only check command."""

    command: tuple[str, ...]
    status: CheckStatus
    exit_code: int | None
    stdout: str
    stderr: str

    def to_dict(self) -> dict[str, object]:
        return {
            "command": list(self.command),
            "status": self.status,
            "exit_code": self.exit_code,
            "stdout": self.stdout,
            "stderr": self.stderr,
        }

    def to_prompt_payload(self) -> dict[str, object]:
        return self.to_dict()


@dataclass(frozen=True)
class ReviewContext:
    """All redacted evidence sent to Hy3 for code-change review."""

    review_scope: ReviewScope
    diff: str
    changed_files: tuple[ChangedFile, ...]
    file_contexts: tuple[FileReviewContext, ...]
    related_contexts: tuple[RelatedContext, ...]
    risk_signals: tuple[str, ...]
    check_results: tuple[CheckResult, ...]
    git_status_before: tuple[str, ...]
    remaining_validation_boundaries: tuple[str, ...] = ()
    review_strategy: str = ""
    file_change_summaries: tuple[str, ...] = ()

    def to_prompt_payload(self) -> dict[str, object]:
        return {
            "review_scope": self.review_scope,
            "review_strategy": self.review_strategy,
            "file_change_summaries": list(self.file_change_summaries),
            "diff": self.diff,
            "changed_files": [file.to_dict() for file in self.changed_files],
            "file_contexts": [
                context.to_prompt_payload() for context in self.file_contexts
            ],
            "related_contexts": [
                context.to_prompt_payload() for context in self.related_contexts
            ],
            "risk_signals": list(self.risk_signals),
            "check_results": [
                result.to_prompt_payload() for result in self.check_results
            ],
            "git_status_before": list(self.git_status_before),
            "remaining_validation_boundaries": list(
                self.remaining_validation_boundaries
            ),
        }

    def evidence_text(self) -> str:
        parts = [
            self.review_strategy,
            *self.file_change_summaries,
            self.diff,
            *self.risk_signals,
            *self.git_status_before,
        ]
        for context in self.file_contexts:
            parts.extend(
                [
                    context.before_excerpt,
                    context.after_excerpt,
                    *context.symbols,
                    *context.notes,
                ]
            )
        for context in self.related_contexts:
            parts.extend([context.reason, context.excerpt])
        for result in self.check_results:
            parts.extend([" ".join(result.command), result.stdout, result.stderr])
        return "\n".join(part for part in parts if part)


@dataclass(frozen=True)
class ReviewFinding:
    """One evidence-backed code review finding."""

    severity: FindingSeverity
    title: str
    path: str
    line: int | None
    evidence: str
    impact: str
    minimal_fix: str
    test_suggestion: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "severity": self.severity,
            "title": self.title,
            "path": self.path,
            "line": self.line,
            "evidence": self.evidence,
            "impact": self.impact,
            "minimal_fix": self.minimal_fix,
            "test_suggestion": self.test_suggestion,
        }


@dataclass(frozen=True)
class ReviewSynthesis:
    """Hy3's structured review synthesis after parser verification."""

    summary: str
    findings: tuple[ReviewFinding, ...]
    remaining_validation_boundaries: tuple[str, ...]


@dataclass(frozen=True)
class ReviewReport:
    """The final MCP-visible code review report."""

    status: ReviewStatus
    summary: str
    review_scope: ReviewScope
    changed_files: tuple[ChangedFile, ...]
    findings: tuple[ReviewFinding, ...]
    risk_signals: tuple[str, ...]
    check_results: tuple[CheckResult, ...]
    remaining_validation_boundaries: tuple[str, ...]
    git_status_before: tuple[str, ...]
    git_status_after: tuple[str, ...]
    warnings: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, object]:
        return {
            "status": self.status,
            "summary": self.summary,
            "review_scope": self.review_scope,
            "changed_files": [file.to_dict() for file in self.changed_files],
            "findings": [finding.to_dict() for finding in self.findings],
            "risk_signals": list(self.risk_signals),
            "check_results": [result.to_dict() for result in self.check_results],
            "remaining_validation_boundaries": list(
                self.remaining_validation_boundaries
            ),
            "git_status_before": list(self.git_status_before),
            "git_status_after": list(self.git_status_after),
            "warnings": list(self.warnings),
        }


def validate_relative_path(value: str, field_name: str = "path") -> None:
    """Ensure Git paths remain project-relative and do not escape the project."""
    path = PurePath(value)
    if not value.strip() or path.is_absolute() or ".." in path.parts:
        raise ReviewInputError(f"{field_name} must contain project-relative paths.")


def _validate_git_ref(value: str, field_name: str) -> None:
    invalid = (
        not value.strip()
        or value.startswith("-")
        or ".." in value
        or any(character.isspace() for character in value)
        or any(character in value for character in "\\^~:")
    )
    allowed = all(
        character.isalnum() or character in "._/-"
        for character in value
    )
    if invalid or not allowed:
        raise ReviewInputError(f"{field_name} is not an allowed Git ref value.")
