import json
import subprocess
import sys
from pathlib import Path

from hy3_dev_mcp.features.code_change_review.check_runner import (
    ReadOnlyCheckRunner,
)
from hy3_dev_mcp.features.code_change_review.context_collector import (
    ReviewContextCollector,
)
from hy3_dev_mcp.features.code_change_review.git_diff import GitDiffReader
from hy3_dev_mcp.features.code_change_review.schemas import (
    ReviewContext,
    ReviewRequest,
    ReviewSynthesis,
)
from hy3_dev_mcp.features.code_change_review.service import (
    CodeChangeReviewService,
)


class FakeReviewAnalyzer:
    def __init__(self) -> None:
        self.contexts: list[ReviewContext] = []

    def review(self, context: ReviewContext) -> ReviewSynthesis:
        self.contexts.append(context)
        findings = []
        if "return None" in context.diff:
            findings.append(
                {
                    "severity": "阻塞",
                    "title": "调用契约被破坏",
                    "path": "app.py",
                    "line": 2,
                    "evidence": "return None",
                    "impact": "调用方期望整数返回值时会失败。",
                    "minimal_fix": "保持整数返回值或同步更新调用方。",
                    "test_suggestion": "运行 tests/test_app.py 覆盖返回值。",
                }
            )
        if "timeout_seconds" in context.diff and "config.json" in context.diff:
            findings.append(
                {
                    "severity": "重要",
                    "title": "配置字段兼容性风险",
                    "path": "config.json",
                    "line": 2,
                    "evidence": "timeout_seconds",
                    "impact": "旧配置读取方可能仍使用 timeout 字段。",
                    "minimal_fix": "保留兼容字段或同步更新读取方。",
                    "test_suggestion": "覆盖旧 config.json 仍能加载的场景。",
                }
            )
        if "generated_line_450" in context.diff:
            findings.append(
                {
                    "severity": "一般",
                    "title": "大量无关格式化增加审查风险",
                    "path": "app.py",
                    "line": 1,
                    "evidence": "generated_line_450",
                    "impact": "真实逻辑变更可能被大段格式化掩盖。",
                    "minimal_fix": "拆分格式化和业务改动。",
                    "test_suggestion": None,
                }
            )
        for result in context.check_results:
            if result.status == "failed":
                findings.append(
                    {
                        "severity": "阻塞",
                        "title": "只读检查命令失败",
                        "path": "tests/test_app.py",
                        "line": 1,
                        "evidence": "failed",
                        "impact": "现有验证未通过，合并风险较高。",
                        "minimal_fix": "根据失败输出修复后重跑检查。",
                        "test_suggestion": "重跑失败的检查命令。",
                    }
                )
            if result.status == "timeout":
                findings.append(
                    {
                        "severity": "重要",
                        "title": "只读检查命令超时",
                        "path": "tests/test_app.py",
                        "line": 1,
                        "evidence": "timeout",
                        "impact": "无法确认测试是否通过。",
                        "minimal_fix": "缩小测试范围或调查超时原因。",
                        "test_suggestion": "使用更具体的测试命令复现。",
                    }
                )
        content = json.dumps(
            {
                "summary": (
                    "发现调用契约风险。"
                    if findings
                    else "未发现明确的阻塞性风险。"
                ),
                "findings": findings,
                "remaining_validation_boundaries": ["未进行真实业务端到端验证。"],
            },
            ensure_ascii=False,
        )
        from hy3_dev_mcp.features.code_change_review.hy3_review import _parse_review

        return _parse_review(content, context)


def _project(tmp_path: Path) -> Path:
    project = tmp_path / "project"
    project.mkdir(parents=True)
    (project / "app.py").write_text(
        "def load(value: int) -> int:\n"
        "    return value + 1\n",
        encoding="utf-8",
    )
    (project / "caller.py").write_text(
        "from app import load\n\n"
        "def use() -> int:\n"
        "    return load(1) + 2\n",
        encoding="utf-8",
    )
    tests = project / "tests"
    tests.mkdir()
    (tests / "test_app.py").write_text(
        "from app import load\n\n"
        "def test_load() -> None:\n"
        "    assert load(1) == 2\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "init", "-q", str(project)], check=True)
    subprocess.run(["git", "-C", str(project), "add", "."], check=True)
    subprocess.run(
        ["git", "-C", str(project), "commit", "-m", "initial"],
        check=True,
        capture_output=True,
    )
    return project


def _service(analyzer: FakeReviewAnalyzer) -> CodeChangeReviewService:
    reader = GitDiffReader()
    return CodeChangeReviewService(
        analyzer=analyzer,
        git_reader=reader,
        context_collector=ReviewContextCollector(reader),
        check_runner=ReadOnlyCheckRunner(),
    )


def test_reviews_uncommitted_diff_with_related_context(tmp_path: Path) -> None:
    project = _project(tmp_path)
    (project / "app.py").write_text(
        "def load(value: int) -> int:\n"
        "    return None\n",
        encoding="utf-8",
    )
    analyzer = FakeReviewAnalyzer()

    report = _service(analyzer).review(ReviewRequest(project_path=str(project)))

    assert report.status == "reviewed"
    assert report.findings[0].severity == "阻塞"
    assert report.changed_files[0].path == "app.py"
    assert any(context.path == "caller.py" for context in analyzer.contexts[0].related_contexts)
    assert report.git_status_before == report.git_status_after


def test_uncommitted_review_includes_staged_and_unstaged_changes(
    tmp_path: Path,
) -> None:
    project = _project(tmp_path)
    (project / "app.py").write_text(
        "def load(value: int) -> int:\n"
        "    return value + 2\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "-C", str(project), "add", "app.py"], check=True)
    (project / "app.py").write_text(
        "def load(value: int) -> int:\n"
        "    return None\n",
        encoding="utf-8",
    )
    analyzer = FakeReviewAnalyzer()

    report = _service(analyzer).review(ReviewRequest(project_path=str(project)))

    assert report.status == "reviewed"
    assert "return value + 1" in analyzer.contexts[0].diff
    assert "return value + 2" not in analyzer.contexts[0].diff
    assert "return None" in analyzer.contexts[0].file_contexts[0].after_excerpt
    assert report.findings[0].severity == "阻塞"


def test_reviews_staged_diff(tmp_path: Path) -> None:
    project = _project(tmp_path)
    (project / "app.py").write_text(
        "def load(value: int) -> int:\n"
        "    return None\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "-C", str(project), "add", "app.py"], check=True)
    analyzer = FakeReviewAnalyzer()

    report = _service(analyzer).review(
        ReviewRequest(project_path=str(project), review_scope="staged")
    )

    assert report.status == "reviewed"
    assert report.findings[0].path == "app.py"


def test_staged_review_uses_index_after_context_not_worktree(tmp_path: Path) -> None:
    project = _project(tmp_path)
    (project / "app.py").write_text(
        "def load(value: int) -> int:\n"
        "    return value + 2\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "-C", str(project), "add", "app.py"], check=True)
    (project / "app.py").write_text(
        "def load(value: int) -> int:\n"
        "    return value + 99\n",
        encoding="utf-8",
    )
    analyzer = FakeReviewAnalyzer()

    report = _service(analyzer).review(
        ReviewRequest(project_path=str(project), review_scope="staged")
    )

    assert report.status == "reviewed"
    context = analyzer.contexts[0].file_contexts[0]
    assert "return value + 2" in context.after_excerpt
    assert "return value + 99" not in context.after_excerpt


def test_staged_review_uses_index_related_context_not_worktree(
    tmp_path: Path,
) -> None:
    project = _project(tmp_path)
    (project / "app.py").write_text(
        "def load(value: int) -> int:\n"
        "    return None\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "-C", str(project), "add", "app.py"], check=True)
    (project / "caller.py").write_text(
        "from app import load\n\n"
        "def use() -> int:\n"
        "    return load(999) + 2\n",
        encoding="utf-8",
    )
    analyzer = FakeReviewAnalyzer()

    report = _service(analyzer).review(
        ReviewRequest(project_path=str(project), review_scope="staged")
    )

    assert report.status == "reviewed"
    caller_context = next(
        context
        for context in analyzer.contexts[0].related_contexts
        if context.path == "caller.py"
    )
    assert "load(1)" in caller_context.excerpt
    assert "load(999)" not in caller_context.excerpt


def test_reviews_commit_range(tmp_path: Path) -> None:
    project = _project(tmp_path)
    base = subprocess.run(
        ["git", "-C", str(project), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    (project / "app.py").write_text(
        "def load(value: int) -> int:\n"
        "    return None\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "-C", str(project), "add", "app.py"], check=True)
    subprocess.run(
        ["git", "-C", str(project), "commit", "-m", "break load"],
        check=True,
        capture_output=True,
    )
    head = subprocess.run(
        ["git", "-C", str(project), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    analyzer = FakeReviewAnalyzer()

    report = _service(analyzer).review(
        ReviewRequest(
            project_path=str(project),
            review_scope="commit_range",
            base_ref=base,
            head_ref=head,
        )
    )

    assert report.status == "reviewed"
    assert report.findings[0].title == "调用契约被破坏"


def test_commit_range_review_uses_head_ref_after_context(tmp_path: Path) -> None:
    project = _project(tmp_path)
    base = subprocess.run(
        ["git", "-C", str(project), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    (project / "app.py").write_text(
        "def load(value: int) -> int:\n"
        "    return value + 2\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "-C", str(project), "add", "app.py"], check=True)
    subprocess.run(
        ["git", "-C", str(project), "commit", "-m", "change load"],
        check=True,
        capture_output=True,
    )
    head = subprocess.run(
        ["git", "-C", str(project), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    (project / "app.py").write_text(
        "def load(value: int) -> int:\n"
        "    return value + 99\n",
        encoding="utf-8",
    )
    analyzer = FakeReviewAnalyzer()

    report = _service(analyzer).review(
        ReviewRequest(
            project_path=str(project),
            review_scope="commit_range",
            base_ref=base,
            head_ref=head,
        )
    )

    assert report.status == "reviewed"
    context = analyzer.contexts[0].file_contexts[0]
    assert "return value + 2" in context.after_excerpt
    assert "return value + 99" not in context.after_excerpt


def test_no_changes_does_not_call_hy3(tmp_path: Path) -> None:
    project = _project(tmp_path)
    analyzer = FakeReviewAnalyzer()

    report = _service(analyzer).review(ReviewRequest(project_path=str(project)))

    assert report.status == "no_changes"
    assert analyzer.contexts == []


def test_no_changes_does_not_require_an_hy3_analyzer(tmp_path: Path) -> None:
    project = _project(tmp_path)
    reader = GitDiffReader()
    service = CodeChangeReviewService(
        analyzer=None,
        git_reader=reader,
        context_collector=ReviewContextCollector(reader),
        check_runner=ReadOnlyCheckRunner(),
    )

    report = service.review(ReviewRequest(project_path=str(project)))

    assert report.status == "no_changes"


def test_untracked_new_file_is_reviewed_as_uncommitted_diff(tmp_path: Path) -> None:
    project = _project(tmp_path)
    (project / "new_tool.py").write_text(
        "def created() -> int:\n"
        "    return 3\n",
        encoding="utf-8",
    )
    analyzer = FakeReviewAnalyzer()

    report = _service(analyzer).review(ReviewRequest(project_path=str(project)))

    assert report.status == "reviewed"
    assert any(file.path == "new_tool.py" and file.status == "added" for file in report.changed_files)
    assert "new_tool.py" in analyzer.contexts[0].diff


def test_empty_untracked_file_is_reviewed_as_uncommitted_diff(tmp_path: Path) -> None:
    project = _project(tmp_path)
    (project / "empty.py").write_text("", encoding="utf-8")
    analyzer = FakeReviewAnalyzer()

    report = _service(analyzer).review(ReviewRequest(project_path=str(project)))

    assert report.status == "reviewed"
    assert any(file.path == "empty.py" and file.status == "added" for file in report.changed_files)
    assert "empty.py" in analyzer.contexts[0].diff


def test_config_json_compatibility_risk_fixture(tmp_path: Path) -> None:
    project = _project(tmp_path)
    (project / "config.json").write_text('{"timeout": 30}\n', encoding="utf-8")
    (project / "settings.py").write_text(
        "import json\n\n"
        "def load_timeout() -> int:\n"
        "    return json.loads(open('config.json', encoding='utf-8').read())['timeout']\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "-C", str(project), "add", "."], check=True)
    subprocess.run(
        ["git", "-C", str(project), "commit", "-m", "add config"],
        check=True,
        capture_output=True,
    )
    (project / "config.json").write_text(
        '{"timeout_seconds": 30}\n',
        encoding="utf-8",
    )
    analyzer = FakeReviewAnalyzer()

    report = _service(analyzer).review(ReviewRequest(project_path=str(project)))

    assert report.status == "reviewed"
    assert report.findings[0].title == "配置字段兼容性风险"
    assert any(file.path == "config.json" and file.is_config for file in report.changed_files)


def test_large_formatting_diff_is_flagged(tmp_path: Path) -> None:
    project = _project(tmp_path)
    generated = "\n".join(f"generated_line_{index} = {index}" for index in range(451))
    (project / "app.py").write_text(generated + "\n", encoding="utf-8")
    analyzer = FakeReviewAnalyzer()

    report = _service(analyzer).review(ReviewRequest(project_path=str(project)))

    assert report.status == "reviewed"
    assert any("行数较大" in signal for signal in report.risk_signals)
    assert report.findings[0].title == "大量无关格式化增加审查风险"


def test_large_project_diff_is_split_without_skipping_review(tmp_path: Path) -> None:
    project = _project(tmp_path)
    large_doc = "\n".join(f"line {index}" for index in range(2500))
    (project / "README.md").write_text(large_doc, encoding="utf-8")
    (project / "app.py").write_text(
        "def load(value: int) -> int:\n"
        "    return None\n",
        encoding="utf-8",
    )
    analyzer = FakeReviewAnalyzer()

    report = _service(analyzer).review(ReviewRequest(project_path=str(project)))

    assert report.status == "reviewed"
    assert len(analyzer.contexts) > 1
    assert all(
        "不会截断或跳过" in context.review_strategy
        for context in analyzer.contexts
    )
    assert any("line 0" in context.diff for context in analyzer.contexts)
    assert any("line 2499" in context.diff for context in analyzer.contexts)
    assert any("return None" in context.diff for context in analyzer.contexts)
    assert report.findings[0].severity == "阻塞"


def test_clean_small_diff_does_not_fabricate_serious_findings(tmp_path: Path) -> None:
    project = _project(tmp_path)
    (project / "README.md").write_text("Small documentation note.\n", encoding="utf-8")
    analyzer = FakeReviewAnalyzer()

    report = _service(analyzer).review(ReviewRequest(project_path=str(project)))

    assert report.status == "reviewed"
    assert report.findings == ()
    assert "未发现" in report.summary


def test_confirmed_read_only_check_output_is_redacted(tmp_path: Path) -> None:
    project = _project(tmp_path)
    (project / "app.py").write_text(
        "def load(value: int) -> int:\n"
        "    return value + 1\n"
        "\n"
        "HELPER_VALUE = 1\n",
        encoding="utf-8",
    )
    secret_script = project / "tests" / "test_secret_output.py"
    secret_script.write_text(
        "def test_secret() -> None:\n"
        "    print('api_key=super-secret-value')\n"
        "    assert True\n",
        encoding="utf-8",
    )
    analyzer = FakeReviewAnalyzer()

    report = _service(analyzer).review(
        ReviewRequest(
            project_path=str(project),
            check_commands=((sys.executable, "-m", "pytest", "-q", "-s"),),
            confirm_check_commands=True,
        )
    )

    assert report.status == "reviewed"
    assert report.check_results[0].status == "success"
    assert "super-secret-value" not in report.check_results[0].stdout
    assert "super-secret-value" not in analyzer.contexts[0].check_results[0].stdout
    assert not (project / ".pytest_cache").exists()
    assert not any(project.rglob("__pycache__"))


def test_confirmed_read_only_check_failure_is_reported(tmp_path: Path) -> None:
    project = _project(tmp_path)
    (project / "app.py").write_text(
        "def load(value: int) -> int:\n"
        "    return value + 2\n",
        encoding="utf-8",
    )
    analyzer = FakeReviewAnalyzer()

    report = _service(analyzer).review(
        ReviewRequest(
            project_path=str(project),
            check_commands=((sys.executable, "-m", "pytest", "-q"),),
            confirm_check_commands=True,
        )
    )

    assert report.status == "reviewed"
    assert report.check_results[0].status == "failed"
    assert report.findings[0].title == "只读检查命令失败"


def test_confirmed_read_only_check_timeout_is_reported(tmp_path: Path) -> None:
    project = _project(tmp_path)
    (project / "app.py").write_text(
        "def load(value: int) -> int:\n"
        "    return value + 1\n"
        "\n"
        "TIMEOUT_TEST_MARKER = True\n",
        encoding="utf-8",
    )
    (project / "tests" / "test_timeout.py").write_text(
        "import time\n\n"
        "def test_timeout() -> None:\n"
        "    time.sleep(2)\n",
        encoding="utf-8",
    )
    analyzer = FakeReviewAnalyzer()

    report = _service(analyzer).review(
        ReviewRequest(
            project_path=str(project),
            check_commands=((sys.executable, "-m", "pytest", "-q"),),
            confirm_check_commands=True,
            check_timeout_seconds=0.1,
        )
    )

    assert report.status == "reviewed"
    assert report.check_results[0].status == "timeout"
    assert report.findings[0].title == "只读检查命令超时"


def test_check_command_mutation_stops_review(tmp_path: Path) -> None:
    project = _project(tmp_path)
    (project / "app.py").write_text(
        "def load(value: int) -> int:\n"
        "    return value + 2\n",
        encoding="utf-8",
    )
    mutate_test = project / "tests" / "test_mutation.py"
    mutate_test.write_text(
        "from pathlib import Path\n\n"
        "def test_mutation() -> None:\n"
        "    Path('created_by_test.txt').write_text('changed', encoding='utf-8')\n",
        encoding="utf-8",
    )
    analyzer = FakeReviewAnalyzer()

    report = _service(analyzer).review(
        ReviewRequest(
            project_path=str(project),
            check_commands=((sys.executable, "-m", "pytest", "-q"),),
            confirm_check_commands=True,
        )
    )

    assert report.status == "read_only_violation"
    assert analyzer.contexts == []


def test_check_command_mutation_in_protected_directory_stops_review(tmp_path: Path) -> None:
    project = _project(tmp_path)
    (project / "app.py").write_text(
        "def load(value: int) -> int:\n"
        "    return value + 2\n",
        encoding="utf-8",
    )
    mutate_test = project / "tests" / "test_cache_mutation.py"
    mutate_test.write_text(
        "from pathlib import Path\n\n"
        "def test_mutation() -> None:\n"
        "    cache = Path('.pytest_cache')\n"
        "    cache.mkdir(exist_ok=True)\n"
        "    (cache / 'created-by-test').write_text('changed', encoding='utf-8')\n",
        encoding="utf-8",
    )
    analyzer = FakeReviewAnalyzer()

    report = _service(analyzer).review(
        ReviewRequest(
            project_path=str(project),
            check_commands=((sys.executable, "-m", "pytest", "-q"),),
            confirm_check_commands=True,
        )
    )

    assert report.status == "read_only_violation"
    assert analyzer.contexts == []


def test_can_review_tool2_generated_uncommitted_diff_manually(tmp_path: Path) -> None:
    project = _project(tmp_path)
    (project / "app.py").write_text(
        "def load(value: int) -> int:\n"
        "    return value + 2\n",
        encoding="utf-8",
    )
    analyzer = FakeReviewAnalyzer()

    report = _service(analyzer).review(ReviewRequest(project_path=str(project)))

    assert report.status == "reviewed"
    assert analyzer.contexts
    assert all("implement_with_constraints" not in signal for signal in report.risk_signals)
