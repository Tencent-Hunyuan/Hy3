import json
import subprocess
import sys
from pathlib import Path

import pytest

from hy3_dev_mcp.features.code_change_review.check_runner import (
    CheckCommandError,
    ReadOnlyCheckRunner,
)
from hy3_dev_mcp.features.code_change_review.git_diff import (
    GitDiffReader,
    _non_interactive_git_environment,
)
from hy3_dev_mcp.features.code_change_review.hy3_review import (
    ReviewAnalysisError,
    _parse_review,
)
from hy3_dev_mcp.features.code_change_review.request_parser import (
    parse_review_request,
)
from hy3_dev_mcp.features.code_change_review.redaction import redacted_text
from hy3_dev_mcp.features.code_change_review.schemas import (
    CheckResult,
    ChangedFile,
    FileReviewContext,
    RelatedContext,
    ReviewContext,
    ReviewInputError,
    ReviewRequest,
)
from hy3_dev_mcp.features.code_change_review.service import (
    _review_batches,
    _split_complete_text,
)


def test_review_request_requires_confirmed_check_commands() -> None:
    with pytest.raises(ReviewInputError, match="confirm_check_commands"):
        ReviewRequest(
            project_path="D:/project",
            check_commands=((sys.executable, "-m", "pytest", "-q"),),
        )


def test_commit_range_requires_base_and_head_refs() -> None:
    with pytest.raises(ReviewInputError, match="base_ref and head_ref"):
        ReviewRequest(project_path="D:/project", review_scope="commit_range")


def test_commit_range_rejects_unsafe_git_refs() -> None:
    with pytest.raises(ReviewInputError, match="Git ref"):
        ReviewRequest(
            project_path="D:/project",
            review_scope="commit_range",
            base_ref="main;rm",
            head_ref="feature",
        )


@pytest.mark.parametrize(
    "command",
    [
        ("powershell", "-Command", "pytest"),
        ("python", "-c", "print('bad')"),
        ("pip", "install", "pytest"),
        ("pytest", "--fix"),
        ("pytest", "--junitxml", "report.xml"),
        ("pytest", "--junitxml=report.xml"),
        ("pytest", "--log-file", "review.log"),
        ("pytest", "--log-file=review.log"),
        ("pytest", "--override-ini", "cache_dir=.cache"),
        ("pytest", "--override-ini=cache_dir=.cache"),
        ("pytest", "--basetemp", "tmp"),
        ("pytest", "--last-failed"),
        ("pytest", "--cov", "app"),
        ("pytest", "--cov-report=html"),
        ("ruff", "check", "--fix"),
        ("ruff", "check", "--add-noqa"),
        ("ruff", "check", "--unsafe-fixes"),
        ("ruff", "format", "."),
        (sys.executable, "-m", "ruff", "format", "."),
        ("mypy", "--install-types", "."), 
        ("mypy", "--cache-dir", ".mypy_cache", "."),
        (sys.executable, "-m", "mypy", "--install-types", "."),
        ("bandit", "-r", ".", "-o", "report.json"),
        ("bandit", "-r", ".", "-o=report.json"),
        ("bandit", "-r", ".", "--output", "report.json"),
        ("bandit", "-r", ".", "--output-file", "report.json"),
        ("bandit", "-r", ".", "--output-file=report.json"),
        ("pyright", "--outputjson", "report.json"),
        ("pyright", "--createstub", "package_name"),
        ("pytest", "-q", "tests", "&&", "del", "app.py"),
    ],
)
def test_check_runner_rejects_shell_installers_and_writing_args(
    command: tuple[str, ...],
) -> None:
    with pytest.raises(CheckCommandError):
        ReadOnlyCheckRunner().validate(command)


@pytest.mark.parametrize(
    "command",
    [
        ("pytest", "-q"),
        ("ruff", "check", "."),
        ("mypy", "."),
        (sys.executable, "-m", "pytest", "-q"),
        (sys.executable, "-m", "unittest"),
    ],
)
def test_check_runner_accepts_read_only_check_commands(
    command: tuple[str, ...],
) -> None:
    ReadOnlyCheckRunner().validate(command)


def test_redaction_removes_common_secret_shapes() -> None:
    api_key = "abc" + "123456789"
    bearer_token = "secret" + "bearertoken123"
    value = (
        f"api_key='{api_key}'\n"
        f"Authorization: Bearer {bearer_token}\n"
        "https://example.test/?access_token=secret-token"
    )

    redacted = redacted_text(value)

    assert api_key not in redacted
    assert bearer_token not in redacted
    assert "secret-token" not in redacted


def test_hy3_review_parser_sorts_and_filters_findings() -> None:
    context = ReviewContext(
        review_scope="uncommitted",
        diff="diff --git a/app.py b/app.py\n+    return None\n",
        changed_files=(
            ChangedFile(path="app.py", status="modified", is_python=True),
        ),
        file_contexts=(
            FileReviewContext(
                path="app.py",
                status="modified",
                before_excerpt="def load():\n    return 1\n",
                after_excerpt="def load():\n    return None\n",
                symbols=("app.py.load",),
            ),
        ),
        related_contexts=(
            RelatedContext(
                path="tests/test_app.py",
                reason="related_test_context",
                excerpt="assert load() == 1",
            ),
        ),
        risk_signals=("本次 diff 修改 Python 业务代码，但没有测试文件改动。",),
        check_results=(),
        git_status_before=(" M app.py",),
    )
    content = json.dumps(
        {
            "summary": "发现一个真实风险。",
            "findings": [
                {
                    "severity": "建议",
                    "title": "没有测试改动",
                    "path": "app.py",
                    "line": 2,
                    "evidence": "本次 diff 修改 Python 业务代码，但没有测试文件改动。",
                    "impact": "回归可能无法被自动测试捕获。",
                    "minimal_fix": "补充覆盖 load 的测试。",
                    "test_suggestion": "覆盖返回值变化。",
                },
                {
                    "severity": "阻塞",
                    "title": "返回值变成 None",
                    "path": "app.py",
                    "line": 2,
                    "evidence": "return None",
                    "impact": "调用方仍断言返回 1，会直接失败。",
                    "minimal_fix": "恢复返回值或同步调用方。",
                    "test_suggestion": "运行 tests/test_app.py。",
                },
                {
                    "severity": "重要",
                    "title": "虚构路径",
                    "path": "missing.py",
                    "line": 1,
                    "evidence": "return None",
                    "impact": "应被过滤。",
                    "minimal_fix": "无。",
                },
            ],
            "remaining_validation_boundaries": ["未运行 pytest。"],
        },
        ensure_ascii=False,
    )

    synthesis = _parse_review(content, context)

    assert [finding.severity for finding in synthesis.findings] == ["阻塞", "建议"]
    assert all(finding.path == "app.py" for finding in synthesis.findings)


def test_hy3_review_parser_filters_path_only_evidence() -> None:
    context = ReviewContext(
        review_scope="uncommitted",
        diff="diff --git a/app.py b/app.py\n+    return value + 1\n",
        changed_files=(
            ChangedFile(path="app.py", status="modified", is_python=True),
        ),
        file_contexts=(),
        related_contexts=(),
        risk_signals=(),
        check_results=(),
        git_status_before=(" M app.py",),
    )
    content = json.dumps(
        {
            "summary": "路径证据不够。",
            "findings": [
                {
                    "severity": "重要",
                    "title": "证据只有路径",
                    "path": "app.py",
                    "line": 1,
                    "evidence": "app.py",
                    "impact": "应被过滤。",
                    "minimal_fix": "无。",
                }
            ],
            "remaining_validation_boundaries": [],
        },
        ensure_ascii=False,
    )

    synthesis = _parse_review(content, context)

    assert synthesis.findings == ()


def test_hy3_review_parser_rejects_invalid_json() -> None:
    context = ReviewContext(
        review_scope="uncommitted",
        diff="diff",
        changed_files=(),
        file_contexts=(),
        related_contexts=(),
        risk_signals=(),
        check_results=(),
        git_status_before=(),
    )

    with pytest.raises(ReviewAnalysisError, match="No JSON object"):
        _parse_review("not json", context)


def test_git_reader_rejects_sensitive_changed_file(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "init", "-q", str(project)], check=True)
    (project / "app.py").write_text("x = 1\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(project), "add", "."], check=True)
    subprocess.run(
        ["git", "-C", str(project), "commit", "-m", "initial"],
        check=True,
        capture_output=True,
    )
    (project / ".env").write_text("API_KEY=secret\n", encoding="utf-8")

    subprocess.run(["git", "-C", str(project), "add", ".env"], check=True)

    with pytest.raises(ReviewInputError, match="sensitive file"):
        GitDiffReader().collect(
            ReviewRequest(project_path=str(project), review_scope="staged")
        )


def test_review_request_parser_extracts_scope_and_confirmed_checks() -> None:
    parsed = parse_review_request(
        """
        项目路径: D:/project
        审查范围: 提交范围
        提交范围: base123..feature456
        检查命令:
        - python -m pytest -q
        - ruff check .
        确认检查命令: 是
        检查超时: 90
        """
    )

    assert parsed.project_path == "D:/project"
    assert parsed.review_scope == "commit_range"
    assert parsed.base_ref == "base123"
    assert parsed.head_ref == "feature456"
    assert parsed.check_commands == (
        ("python", "-m", "pytest", "-q"),
        ("ruff", "check", "."),
    )
    assert parsed.confirm_check_commands is True
    assert parsed.check_timeout_seconds == 90


def test_review_request_parser_defaults_to_uncommitted_without_settings() -> None:
    parsed = parse_review_request("请审查当前改动")

    assert parsed.review_scope == "uncommitted"
    assert parsed.project_path == ""
    assert parsed.check_commands == ()


@pytest.mark.parametrize(
    ("confirmation", "expected"),
    [
        ("确认一下命令内容", False),
        ("请确认并执行", True),
        ("确认执行只读检查", True),
        ("仅查看命令，不执行", False),
    ],
)
def test_review_request_parser_requires_execution_confirmation(
    confirmation: str,
    expected: bool,
) -> None:
    parsed = parse_review_request(f"确认检查命令: {confirmation}")

    assert parsed.confirm_check_commands is expected


def test_review_batching_preserves_a_long_single_line_of_evidence() -> None:
    long_line = "x" * 70_000
    diff = f"diff --git a/data.txt b/data.txt\n+{long_line}\n"
    context = ReviewContext(
        review_scope="uncommitted",
        diff=diff,
        changed_files=(ChangedFile(path="data.txt", status="modified"),),
        file_contexts=(
            FileReviewContext(
                path="data.txt",
                status="modified",
                before_excerpt="",
                after_excerpt=long_line,
            ),
        ),
        related_contexts=(),
        risk_signals=(),
        check_results=(),
        git_status_before=(),
    )

    parts = _split_complete_text(long_line)
    batches = _review_batches(context)

    assert len(parts) > 1
    assert all(len(part) <= 16_000 for part in parts)
    assert all(part in "\n".join(batch.diff for batch in batches) for part in parts)


def test_review_batching_preserves_complete_long_check_output() -> None:
    long_output = "failure-detail-" * 8_000
    context = ReviewContext(
        review_scope="uncommitted",
        diff="diff --git a/app.py b/app.py\n+value = 1\n",
        changed_files=(ChangedFile(path="app.py", status="modified"),),
        file_contexts=(),
        related_contexts=(),
        risk_signals=(),
        check_results=(
            CheckResult(
                command=("pytest", "-q"),
                status="failed",
                exit_code=1,
                stdout=long_output,
                stderr="",
            ),
        ),
        git_status_before=(),
    )

    parts = _split_complete_text(long_output)
    batches = _review_batches(context)
    combined_output = "\n".join(
        result.stdout
        for batch in batches
        for result in batch.check_results
    )

    assert len(parts) > 1
    assert all(part in combined_output for part in parts)


def test_git_reader_environment_disables_interactive_helpers() -> None:
    environment = _non_interactive_git_environment()

    assert environment["GIT_TERMINAL_PROMPT"] == "0"
    assert environment["GCM_INTERACTIVE"] == "Never"
    assert environment["GIT_PAGER"] == "cat"
    assert environment["PAGER"] == "cat"


def test_check_runner_rejects_empty_command() -> None:
    with pytest.raises(CheckCommandError, match="executable"):
        ReadOnlyCheckRunner().validate(())
