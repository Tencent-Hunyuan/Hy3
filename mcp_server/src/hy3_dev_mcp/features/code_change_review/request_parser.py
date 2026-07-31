"""Parse one natural-language Tool3 request into safe review inputs."""

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass

from hy3_dev_mcp.features.code_change_review.schemas import ReviewScope

_PROJECT_PATH_PATTERN = re.compile(
    r"^\s*(?:项目路径|project[_ ]?path)[:：]\s*(.+?)\s*$",
    re.IGNORECASE,
)
_SCOPE_PATTERN = re.compile(
    r"^\s*(?:审查范围|review[_ ]?scope|范围)[:：]\s*(.+?)\s*$",
    re.IGNORECASE,
)
_RANGE_PATTERN = re.compile(
    r"^\s*(?:提交范围|commit[_ ]?range|range)[:：]\s*(.+?)\s*$",
    re.IGNORECASE,
)
_BASE_PATTERN = re.compile(
    r"^\s*(?:基线提交|base(?:[_ ]?ref)?|起始提交)[:：]\s*(.+?)\s*$",
    re.IGNORECASE,
)
_HEAD_PATTERN = re.compile(
    r"^\s*(?:目标提交|head(?:[_ ]?ref)?|结束提交)[:：]\s*(.+?)\s*$",
    re.IGNORECASE,
)
_CHECK_PATTERN = re.compile(
    r"^\s*(?:检查命令|只读检查|check[_ ]?command(?:s)?)[:：]\s*(.*?)\s*$",
    re.IGNORECASE,
)
_CONFIRM_CHECK_PATTERN = re.compile(
    r"^\s*(?:确认检查命令|确认只读检查|confirm[_ ]?checks?)[:：]\s*(.+?)\s*$",
    re.IGNORECASE,
)
_TIMEOUT_PATTERN = re.compile(
    r"^\s*(?:检查超时|超时|check[_ ]?timeout)[:：]\s*(\d+(?:\.\d+)?)\s*$",
    re.IGNORECASE,
)
_RANGE_VALUE_PATTERN = re.compile(
    r"^\s*([A-Za-z0-9_./-]+)\.\.([A-Za-z0-9_./-]+)\s*$"
)
_CONFIRM_TERMS = (
    "确认",
    "已确认",
    "同意",
    "允许",
    "yes",
    "confirm",
    "confirmed",
)


@dataclass(frozen=True)
class ParsedReviewRequest:
    """Values extracted from one Agent-supplied natural-language request."""

    project_path: str
    review_scope: ReviewScope
    base_ref: str | None
    head_ref: str | None
    check_commands: tuple[tuple[str, ...], ...]
    confirm_check_commands: bool
    check_timeout_seconds: float


def parse_review_request(value: str) -> ParsedReviewRequest:
    """Parse optional review settings without requiring JSON parameters."""
    project_path = ""
    review_scope: ReviewScope = "uncommitted"
    base_ref: str | None = None
    head_ref: str | None = None
    check_commands: list[tuple[str, ...]] = []
    confirm_checks = False
    timeout_seconds = 60.0
    collecting_checks = False

    for line in value.splitlines():
        if match := _PROJECT_PATH_PATTERN.match(line):
            project_path = _clean_value(match.group(1))
            collecting_checks = False
            continue
        if match := _SCOPE_PATTERN.match(line):
            review_scope = _parse_scope(match.group(1))
            collecting_checks = False
            continue
        if match := _RANGE_PATTERN.match(line):
            base_ref, head_ref = _parse_range(match.group(1))
            review_scope = "commit_range"
            collecting_checks = False
            continue
        if match := _BASE_PATTERN.match(line):
            base_ref = _clean_ref(match.group(1))
            review_scope = "commit_range"
            collecting_checks = False
            continue
        if match := _HEAD_PATTERN.match(line):
            head_ref = _clean_ref(match.group(1))
            review_scope = "commit_range"
            collecting_checks = False
            continue
        if match := _CHECK_PATTERN.match(line):
            inline_command = match.group(1).strip()
            collecting_checks = not inline_command
            if inline_command:
                command = _split_command(inline_command)
                if command:
                    check_commands.append(command)
            continue
        if collecting_checks and line.lstrip().startswith(("-", "*")):
            command = _split_command(line.lstrip()[1:].strip())
            if command:
                check_commands.append(command)
            continue
        if match := _CONFIRM_CHECK_PATTERN.match(line):
            confirm_checks = _is_confirmed(match.group(1))
            collecting_checks = False
            continue
        if match := _TIMEOUT_PATTERN.match(line):
            timeout_seconds = float(match.group(1))
            collecting_checks = False
            continue
        collecting_checks = False

    if not base_ref or not head_ref:
        inferred_range = _RANGE_VALUE_PATTERN.search(value)
        if inferred_range:
            base_ref = _clean_ref(inferred_range.group(1))
            head_ref = _clean_ref(inferred_range.group(2))
            review_scope = "commit_range"

    return ParsedReviewRequest(
        project_path=project_path,
        review_scope=review_scope,
        base_ref=base_ref,
        head_ref=head_ref,
        check_commands=tuple(dict.fromkeys(check_commands)),
        confirm_check_commands=confirm_checks,
        check_timeout_seconds=timeout_seconds,
    )


def _parse_scope(value: str) -> ReviewScope:
    normalized = value.strip().lower()
    if normalized in {"暂存", "暂存区", "staged", "cached", "index"}:
        return "staged"
    if normalized in {
        "提交范围",
        "提交之间",
        "commit_range",
        "commit range",
        "range",
    }:
        return "commit_range"
    return "uncommitted"


def _parse_range(value: str) -> tuple[str, str]:
    match = _RANGE_VALUE_PATTERN.fullmatch(_clean_value(value))
    if not match:
        return "", ""
    return _clean_ref(match.group(1)), _clean_ref(match.group(2))


def _split_command(value: str) -> tuple[str, ...]:
    lexer = shlex.shlex(value.strip(), posix=False)
    lexer.whitespace_split = True
    return tuple(
        token.strip("\"'")
        for token in lexer
        if token.strip("\"'")
    )


def _clean_value(value: str) -> str:
    return value.strip().strip("\"'")


def _clean_ref(value: str) -> str:
    return _clean_value(value).strip()


def _is_confirmed(value: str) -> bool:
    normalized = value.strip().lower()
    if not normalized:
        return False
    if any(
        phrase in normalized
        for phrase in (
            "不要执行",
            "不执行",
            "无需执行",
            "不要运行",
            "不运行",
            "仅查看",
            "只查看",
            "仅审查",
            "只审查",
        )
    ):
        return False
    if normalized in {
        "是",
        "是的",
        "yes",
        "true",
        "确认",
        "已确认",
        "允许",
    }:
        return True
    return any(
        phrase in normalized
        for phrase in (
            "确认执行",
            "确认并执行",
            "确认后执行",
            "确认运行",
            "确认并运行",
            "确认后运行",
            "已确认执行",
            "已确认运行",
            "允许执行",
            "允许运行",
            "同意执行",
            "同意运行",
            "执行检查",
            "运行检查",
            "confirm and run",
            "confirm and execute",
            "confirmed run",
            "confirmed execute",
            "allow run",
            "allow execute",
        )
    )
