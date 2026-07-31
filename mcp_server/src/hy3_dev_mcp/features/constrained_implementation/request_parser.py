"""Parse one natural-language Tool2 request into safe runtime inputs."""

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass

_CONTRACT_ID_PATTERN = re.compile(
    r"(?:contract[_ -]?id|契约\s*ID|契约编号)[:：\s]+([0-9a-f]{32})",
    re.IGNORECASE,
)
_PROJECT_PATH_PATTERN = re.compile(
    r"^\s*(?:项目路径|project[_ ]?path)[:：]\s*(.+?)\s*$",
    re.IGNORECASE,
)
_CONSTRAINT_PATTERN = re.compile(
    r"^\s*(?:约束|constraints?)[:：]\s*(.*?)\s*$",
    re.IGNORECASE,
)
_SMOKE_TEST_PATTERN = re.compile(
    r"^\s*(?:smoke\s*test|测试命令|验证命令)[:：]\s*(.+?)\s*$",
    re.IGNORECASE,
)
_OUTPUT_PATH_PATTERN = re.compile(
    r"^\s*(?:预期输出文件|预期输出路径|expected\s*output\s*(?:path|file)s?)"
    r"[:：]\s*(.+?)\s*$",
    re.IGNORECASE,
)
_OUTPUT_TEXT_PATTERN = re.compile(
    r"^\s*(?:预期输出文本|expected\s*output\s*text)[:：]\s*(.+?)\s*$",
    re.IGNORECASE,
)
_NEGATIVE_CONFIRM_TERMS = (
    "不确认",
    "不用确认",
    "不需要确认",
    "先不确认",
    "不要执行",
    "不执行",
    "不运行",
    "先不执行",
    "别执行",
    "取消执行",
    "拒绝执行",
    "暂不执行",
    "不应用",
    "不批准",
    "do not run",
    "don't run",
    "do not apply",
    "don't apply",
    "cancel",
    "reject",
)


@dataclass(frozen=True)
class ParsedImplementationRequest:
    """Runtime values extracted from a single Agent-supplied request string."""

    request: str
    project_path: str
    constraints: tuple[str, ...]
    contract_id: str | None
    confirm: bool
    smoke_test_command: tuple[str, ...] | None
    expected_output_paths: tuple[str, ...]
    expected_output_text: tuple[tuple[str, tuple[str, ...]], ...]


def parse_implementation_request(value: str) -> ParsedImplementationRequest:
    """Extract optional project and verification details without requiring JSON."""
    contract_match = _CONTRACT_ID_PATTERN.search(value)
    contract_id = contract_match.group(1) if contract_match else None
    confirm = bool(contract_id) and _has_explicit_confirmation(value)

    project_path = ""
    constraints: list[str] = []
    smoke_test_command: tuple[str, ...] | None = None
    output_paths: list[str] = []
    output_text: list[tuple[str, tuple[str, ...]]] = []
    collecting_constraints = False

    for line in value.splitlines():
        if match := _PROJECT_PATH_PATTERN.match(line):
            project_path = _clean_value(match.group(1))
            collecting_constraints = False
            continue
        if match := _CONSTRAINT_PATTERN.match(line):
            inline_constraint = match.group(1).strip()
            collecting_constraints = not inline_constraint
            if inline_constraint:
                constraints.append(inline_constraint)
            continue
        if collecting_constraints and line.lstrip().startswith(("-", "*")):
            constraint = line.lstrip()[1:].strip()
            if constraint:
                constraints.append(constraint)
            continue
        if match := _SMOKE_TEST_PATTERN.match(line):
            smoke_test_command = _split_command(match.group(1))
            collecting_constraints = False
            continue
        if match := _OUTPUT_PATH_PATTERN.match(line):
            output_paths.extend(_split_paths(match.group(1)))
            collecting_constraints = False
            continue
        if match := _OUTPUT_TEXT_PATTERN.match(line):
            output_text.extend(_split_output_text(match.group(1)))
            collecting_constraints = False
            continue
        collecting_constraints = False

    return ParsedImplementationRequest(
        request="" if confirm else value,
        project_path=project_path,
        constraints=tuple(dict.fromkeys(constraints)),
        contract_id=contract_id,
        confirm=confirm,
        smoke_test_command=smoke_test_command,
        expected_output_paths=tuple(dict.fromkeys(output_paths)),
        expected_output_text=tuple(output_text),
    )


def _split_command(value: str) -> tuple[str, ...]:
    lexer = shlex.shlex(value.strip(), posix=False)
    lexer.whitespace_split = True
    return tuple(token.strip("\"'") for token in lexer if token.strip("\"'"))


def _split_paths(value: str) -> tuple[str, ...]:
    return tuple(
        _clean_value(item)
        for item in re.split(r"[,，;；]", value)
        if _clean_value(item)
    )


def _split_output_text(value: str) -> tuple[tuple[str, tuple[str, ...]], ...]:
    if "=>" not in value:
        return ()
    path_value, text_values = value.split("=>", 1)
    path = _clean_value(path_value)
    values = tuple(
        item.strip()
        for item in text_values.split("|")
        if item.strip()
    )
    return ((path, values),) if path and values else ()


def _clean_value(value: str) -> str:
    return value.strip().strip("\"'")


def _has_explicit_confirmation(value: str) -> bool:
    normalized = value.lower()
    if any(term in normalized for term in _NEGATIVE_CONFIRM_TERMS):
        return False
    if "?" in normalized or "？" in normalized:
        return False
    if normalized.strip() in {
        "确认执行",
        "确认并执行",
        "同意执行",
        "批准执行",
        "允许执行",
        "apply contract",
        "confirm and run",
        "go ahead and run",
        "run it",
    }:
        return True
    if re.search(
        r"(?:确认|同意|批准|允许)(?:并|后|，|,|\s)*(?:执行|应用)"
        r"(?:该|这个)?(?:契约|变更)?",
        value,
    ):
        return True
    return bool(
        re.search(
            r"(?:^|[\s，。,:：])执行(?:该|这个)?(?:契约|变更)?"
            r"(?:$|[\s，。！？!?])",
            value,
        )
    )
