"""Complete read-only code-change review workflow."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from hy3_dev_mcp.features.code_change_review.check_runner import (
    CheckCommandError,
    ReadOnlyCheckRunner,
)
from hy3_dev_mcp.features.code_change_review.context_collector import (
    ReviewContextCollector,
)
from hy3_dev_mcp.features.code_change_review.git_diff import (
    GitDiffError,
    GitDiffReader,
)
from hy3_dev_mcp.features.code_change_review.hy3_review import (
    CodeReviewAnalyzer,
)
from hy3_dev_mcp.features.code_change_review.schemas import (
    CheckResult,
    FileReviewContext,
    RelatedContext,
    ReviewContext,
    ReviewReport,
    ReviewRequest,
)

_REVIEW_BATCH_CHARACTER_BUDGET = 48_000


class CodeChangeReviewError(RuntimeError):
    """Raised when code-change review cannot complete safely."""


@dataclass(frozen=True)
class CodeChangeReviewService:
    """Review an existing Git diff without modifying the project."""

    analyzer: CodeReviewAnalyzer | None
    git_reader: GitDiffReader
    context_collector: ReviewContextCollector
    check_runner: ReadOnlyCheckRunner

    def review(self, request: ReviewRequest) -> ReviewReport:
        """Collect evidence, run explicit checks, and ask Hy3 for review findings."""
        request = _with_resolved_project_path(request)
        diff_result = self.git_reader.collect(request)
        if not diff_result.diff.strip():
            return ReviewReport(
                status="no_changes",
                summary="未发现可审查的 Git diff。",
                review_scope=request.review_scope,
                changed_files=(),
                findings=(),
                risk_signals=(),
                check_results=(),
                remaining_validation_boundaries=("没有 diff，因此未调用 Hy3 审查。",),
                git_status_before=diff_result.git_status,
                git_status_after=diff_result.git_status,
            )

        (
            file_contexts,
            related_contexts,
            risk_signals,
        ) = self.context_collector.collect(
            diff_result.project_root,
            request,
            diff_result.changed_files,
        )
        check_results = self._run_checks(request, diff_result)
        try:
            git_status_after_checks = self.git_reader.assert_unchanged(
                diff_result.project_root,
                diff_result.snapshot,
            )
        except GitDiffError as error:
            return ReviewReport(
                status="read_only_violation",
                summary=str(error),
                review_scope=request.review_scope,
                changed_files=diff_result.changed_files,
                findings=(),
                risk_signals=risk_signals,
                check_results=check_results,
                remaining_validation_boundaries=(
                    "用户显式确认的只读检查命令改变了项目文件或 Git 状态，"
                    "本次审查已停止。",
                ),
                git_status_before=diff_result.git_status,
                git_status_after=self.git_reader.git_status(diff_result.project_root),
            )

        file_change_summaries = _file_change_summaries(diff_result.changed_files)
        context = ReviewContext(
            review_scope=request.review_scope,
            diff=diff_result.diff,
            changed_files=diff_result.changed_files,
            file_contexts=file_contexts,
            related_contexts=related_contexts,
            risk_signals=risk_signals,
            check_results=check_results,
            git_status_before=diff_result.git_status,
            remaining_validation_boundaries=_default_validation_boundaries(
                request,
                check_results,
            ),
            review_strategy=(
                "完整 diff、修改文件上下文和关联上下文会按证据批次交给 Hy3；"
                "工具不会截断或跳过任何审查文件。"
            ),
            file_change_summaries=file_change_summaries,
        )
        if self.analyzer is None:
            raise CodeChangeReviewError(
                "Tool 3 found a Git diff, but Hy3 is not configured. "
                "Set HY3_API_KEY, HY3_BASE_URL, and HY3_MODEL before reviewing changes."
            )
        batches = _review_batches(context)
        first_synthesis = self.analyzer.review(batches[0])
        if len(batches) == 1:
            syntheses = (first_synthesis,)
        else:
            with ThreadPoolExecutor(
                max_workers=min(4, len(batches) - 1),
                thread_name_prefix="hy3-review",
            ) as executor:
                remaining = tuple(executor.map(self.analyzer.review, batches[1:]))
            syntheses = (first_synthesis, *remaining)
        synthesis = _merge_syntheses(syntheses)
        boundaries = tuple(
            dict.fromkeys(
                (
                    *context.remaining_validation_boundaries,
                    *synthesis.remaining_validation_boundaries,
                )
            )
        )
        summary = synthesis.summary
        if not synthesis.findings:
            summary = (
                summary
                if "未发现" in summary
                else "未发现明确的阻塞性风险。"
            )
        return ReviewReport(
            status="reviewed",
            summary=summary,
            review_scope=request.review_scope,
            changed_files=diff_result.changed_files,
            findings=synthesis.findings,
            risk_signals=risk_signals,
            check_results=check_results,
            remaining_validation_boundaries=boundaries,
            git_status_before=diff_result.git_status,
            git_status_after=git_status_after_checks,
        )

    def _run_checks(
        self,
        request: ReviewRequest,
        diff_result: object,
    ) -> tuple[CheckResult, ...]:
        if not request.check_commands:
            return ()
        try:
            return self.check_runner.run_all(
                diff_result.project_root,
                request.check_commands,
                request.check_timeout_seconds,
            )
        except CheckCommandError as error:
            raise CodeChangeReviewError(str(error)) from error


def _default_validation_boundaries(
    request: ReviewRequest,
    check_results: tuple[CheckResult, ...],
) -> tuple[str, ...]:
    boundaries: list[str] = []
    if not request.check_commands:
        boundaries.append("本次未执行用户确认的测试、lint、类型检查或安全扫描命令。")
    if any(result.status != "success" for result in check_results):
        boundaries.append("存在失败或超时的只读检查命令，需结合输出继续定位。")
    boundaries.append("真实业务端到端行为仍需由项目既有测试或人工场景验证。")
    return tuple(boundaries)


def _with_resolved_project_path(request: ReviewRequest) -> ReviewRequest:
    if request.project_path.strip():
        return request
    root = _nearest_git_worktree(Path.cwd())
    if root is None:
        raise CodeChangeReviewError(
            "未提供 project_path，且当前启动目录不在 Git 工作区内。"
        )
    return ReviewRequest(
        project_path=str(root),
        request=request.request,
        review_scope=request.review_scope,
        base_ref=request.base_ref,
        head_ref=request.head_ref,
        check_commands=request.check_commands,
        confirm_check_commands=request.confirm_check_commands,
        check_timeout_seconds=request.check_timeout_seconds,
    )


def _nearest_git_worktree(start: Path) -> Path | None:
    current = start.resolve()
    for candidate in (current, *current.parents):
        if (candidate / ".git").exists():
            return candidate
    return None


def _review_batches(context: ReviewContext) -> tuple[ReviewContext, ...]:
    """Partition complete evidence into bounded API calls without dropping content."""
    diff_by_path = _split_diff_by_path(context.diff)
    file_context_by_path = {item.path: item for item in context.file_contexts}
    fragments: list[ReviewContext] = []
    for changed_file in context.changed_files:
        path = changed_file.path
        file_context = file_context_by_path.get(path)
        diff_parts = _split_complete_text(diff_by_path.get(path, ""))
        before_parts = _split_complete_text(
            file_context.before_excerpt if file_context else ""
        )
        after_parts = _split_complete_text(
            file_context.after_excerpt if file_context else ""
        )
        part_count = max(len(diff_parts), len(before_parts), len(after_parts), 1)
        for index in range(part_count):
            partial_context = (
                FileReviewContext(
                    path=path,
                    status=changed_file.status,
                    before_excerpt=_part_at(before_parts, index),
                    after_excerpt=_part_at(after_parts, index),
                    symbols=file_context.symbols if file_context else (),
                    notes=file_context.notes if file_context else (),
                )
                if file_context
                else None
            )
            fragments.append(
                _context_fragment(
                    context,
                    diff=_part_at(diff_parts, index),
                    file_context=partial_context,
                    related_contexts=(),
                )
            )
    fragments.extend(_related_context_fragments(context))
    fragments.extend(_check_result_fragments(context))

    if not fragments:
        return (context,)

    batches: list[ReviewContext] = []
    current: list[ReviewContext] = []
    current_size = 0
    for fragment in fragments:
        fragment_size = len(fragment.evidence_text())
        if current and current_size + fragment_size > _REVIEW_BATCH_CHARACTER_BUDGET:
            batches.append(_merge_batch_fragments(current))
            current = []
            current_size = 0
        current.append(fragment)
        current_size += fragment_size
    if current:
        batches.append(_merge_batch_fragments(current))
    return tuple(batches)


def _context_fragment(
    context: ReviewContext,
    *,
    diff: str,
    file_context: FileReviewContext | None,
    related_contexts: tuple[RelatedContext, ...],
) -> ReviewContext:
    return ReviewContext(
        review_scope=context.review_scope,
        diff=diff,
        changed_files=context.changed_files,
        file_contexts=(file_context,) if file_context else (),
        related_contexts=related_contexts,
        risk_signals=context.risk_signals,
        check_results=(),
        git_status_before=context.git_status_before,
        remaining_validation_boundaries=context.remaining_validation_boundaries,
        review_strategy=context.review_strategy,
        file_change_summaries=context.file_change_summaries,
    )


def _check_result_fragments(context: ReviewContext) -> tuple[ReviewContext, ...]:
    """Split complete check output into evidence fragments without truncation."""
    fragments: list[ReviewContext] = []
    for result in context.check_results:
        stdout_parts = _split_complete_text(result.stdout)
        stderr_parts = _split_complete_text(result.stderr)
        part_count = max(len(stdout_parts), len(stderr_parts), 1)
        for index in range(part_count):
            fragments.append(
                ReviewContext(
                    review_scope=context.review_scope,
                    diff="",
                    changed_files=context.changed_files,
                    file_contexts=(),
                    related_contexts=(),
                    risk_signals=context.risk_signals,
                    check_results=(
                        CheckResult(
                            command=result.command,
                            status=result.status,
                            exit_code=result.exit_code,
                            stdout=_part_at(stdout_parts, index),
                            stderr=_part_at(stderr_parts, index),
                        ),
                    ),
                    git_status_before=context.git_status_before,
                    remaining_validation_boundaries=context.remaining_validation_boundaries,
                    review_strategy=context.review_strategy,
                    file_change_summaries=context.file_change_summaries,
                )
            )
    return tuple(fragments)


def _related_context_fragments(context: ReviewContext) -> tuple[ReviewContext, ...]:
    """Split complete caller, configuration, and test context without omission."""
    fragments: list[ReviewContext] = []
    for related in context.related_contexts:
        for excerpt in _split_complete_text(related.excerpt) or ("",):
            fragments.append(
                ReviewContext(
                    review_scope=context.review_scope,
                    diff="",
                    changed_files=context.changed_files,
                    file_contexts=(),
                    related_contexts=(
                        RelatedContext(
                            path=related.path,
                            reason=related.reason,
                            excerpt=excerpt,
                        ),
                    ),
                    risk_signals=context.risk_signals,
                    check_results=(),
                    git_status_before=context.git_status_before,
                    remaining_validation_boundaries=context.remaining_validation_boundaries,
                    review_strategy=context.review_strategy,
                    file_change_summaries=context.file_change_summaries,
                )
            )
    return tuple(fragments)


def _merge_batch_fragments(fragments: list[ReviewContext]) -> ReviewContext:
    first = fragments[0]
    return ReviewContext(
        review_scope=first.review_scope,
        diff="\n".join(fragment.diff for fragment in fragments if fragment.diff),
        changed_files=first.changed_files,
        file_contexts=tuple(
            context
            for fragment in fragments
            for context in fragment.file_contexts
        ),
        related_contexts=tuple(
            context
            for fragment in fragments
            for context in fragment.related_contexts
        ),
        risk_signals=first.risk_signals,
        check_results=tuple(
            result
            for fragment in fragments
            for result in fragment.check_results
        ),
        git_status_before=first.git_status_before,
        remaining_validation_boundaries=first.remaining_validation_boundaries,
        review_strategy=first.review_strategy,
        file_change_summaries=first.file_change_summaries,
    )


def _split_complete_text(
    value: str,
    max_chars: int = _REVIEW_BATCH_CHARACTER_BUDGET // 3,
) -> tuple[str, ...]:
    if not value:
        return ()
    parts: list[str] = []
    current: list[str] = []
    current_size = 0
    for line in value.splitlines(keepends=True):
        remaining = line
        while remaining:
            available = max_chars - current_size
            if current and available == 0:
                parts.append("".join(current))
                current = []
                current_size = 0
                available = max_chars
            piece = remaining[:available]
            current.append(piece)
            current_size += len(piece)
            remaining = remaining[len(piece):]
            if current_size == max_chars:
                parts.append("".join(current))
                current = []
                current_size = 0
    if current:
        parts.append("".join(current))
    return tuple(parts)


def _part_at(parts: tuple[str, ...], index: int) -> str:
    return parts[index] if index < len(parts) else ""


def _merge_syntheses(
    syntheses: tuple[object, ...],
) -> "ReviewSynthesis":
    from hy3_dev_mcp.features.code_change_review.schemas import ReviewSynthesis

    findings = []
    seen: set[tuple[object, ...]] = set()
    summaries: list[str] = []
    boundaries: list[str] = []
    for synthesis in syntheses:
        summary = getattr(synthesis, "summary", "")
        if summary and summary not in summaries:
            summaries.append(summary)
        boundaries.extend(getattr(synthesis, "remaining_validation_boundaries", ()))
        for finding in getattr(synthesis, "findings", ()):
            key = (
                finding.severity,
                finding.path,
                finding.line,
                finding.title,
                finding.evidence,
            )
            if key not in seen:
                seen.add(key)
                findings.append(finding)
    severity_order = {"阻塞": 0, "重要": 1, "一般": 2, "建议": 3}
    findings.sort(key=lambda item: severity_order[item.severity])
    if not findings:
        summary = "已完成全部证据批次审查，未发现明确的阻塞性风险。"
    else:
        summary = (
            f"已完成全部证据批次审查，共发现 {len(findings)} 条需要关注的问题。"
            + (f" 分批摘要：{'；'.join(summaries)}" if summaries else "")
        )
    return ReviewSynthesis(
        summary=summary,
        findings=tuple(findings),
        remaining_validation_boundaries=tuple(dict.fromkeys(boundaries)),
    )


def _file_change_summaries(changed_files: tuple[object, ...]) -> tuple[str, ...]:
    summaries: list[str] = []
    for file in changed_files:
        path = getattr(file, "path", "")
        status = getattr(file, "status", "")
        additions = getattr(file, "additions", 0)
        deletions = getattr(file, "deletions", 0)
        tags: list[str] = []
        if getattr(file, "is_python", False):
            tags.append("source")
        if getattr(file, "is_test", False):
            tags.append("test")
        if getattr(file, "is_config", False):
            tags.append("config")
        if getattr(file, "is_data", False):
            tags.append("data")
        if getattr(file, "is_sensitive", False):
            tags.append("sensitive")
        summaries.append(
            f"{path} | {status} | +{additions}/-{deletions} | "
            f"{','.join(tags) if tags else 'text'}"
        )
    return tuple(summaries)


def _split_diff_by_path(diff: str) -> dict[str, str]:
    chunks: dict[str, list[str]] = {}
    current_path = ""
    for line in diff.splitlines(keepends=True):
        if line.startswith("diff --git "):
            current_path = _path_from_diff_header(line)
            chunks.setdefault(current_path, [])
        if current_path:
            chunks[current_path].append(line)
    return {path: "".join(lines) for path, lines in chunks.items() if path}


def _path_from_diff_header(line: str) -> str:
    parts = line.strip().split()
    if len(parts) < 4:
        return ""
    path = parts[3]
    if path.startswith("b/"):
        path = path[2:]
    return path.strip('"')
