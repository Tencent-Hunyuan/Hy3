"""MCP handler for the complete code-change review tool."""

from __future__ import annotations

from typing import Annotated, Any

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from hy3_dev_mcp.config import Settings
from hy3_dev_mcp.features.code_change_review.check_runner import (
    ReadOnlyCheckRunner,
)
from hy3_dev_mcp.features.code_change_review.context_collector import (
    ReviewContextCollector,
)
from hy3_dev_mcp.features.code_change_review.git_diff import GitDiffReader
from hy3_dev_mcp.features.code_change_review.hy3_review import (
    Hy3CodeReviewAnalyzer,
)
from hy3_dev_mcp.features.code_change_review.request_parser import (
    parse_review_request,
)
from hy3_dev_mcp.features.code_change_review.schemas import ReviewRequest
from hy3_dev_mcp.features.code_change_review.service import (
    CodeChangeReviewService,
)


def register_code_change_review(server: FastMCP) -> None:
    """Register the full read-only Git diff review workflow."""

    @server.tool(
        name="review_code_changes",
        title="代码变更风险审查助手",
        description="只读审查当前 Git 变更中的 bug、接口破坏、兼容性、安全和测试风险。",
    )
    def review_code_changes(
        request: Annotated[
            str,
            Field(
                default="",
                description=(
                    "可选的自然语言审查请求。Agent 从对话中提取项目路径、"
                    "审查范围、提交范围和已确认的只读检查命令；不需要手写 JSON。"
                    "留空时审查当前工作区的未提交改动。"
                ),
            ),
        ],
    ) -> dict[str, Any]:
        """Review the requested Git worktree diff and return evidence-backed findings."""
        settings = Settings.from_environment(require_hy3=False)
        parsed = parse_review_request(request)
        analyzer = None
        if settings.hy3_api_key and settings.hy3_base_url and settings.hy3_model:
            analyzer = Hy3CodeReviewAnalyzer(
                settings.hy3_api_key,
                base_url=settings.hy3_base_url,
                model=settings.hy3_model,
                timeout_seconds=settings.hy3_timeout_seconds,
            )
        service = CodeChangeReviewService(
            analyzer=analyzer,
            git_reader=GitDiffReader(),
            context_collector=ReviewContextCollector(),
            check_runner=ReadOnlyCheckRunner(),
        )
        result = service.review(
            ReviewRequest(
                project_path=parsed.project_path,
                review_scope=parsed.review_scope,
                base_ref=parsed.base_ref,
                head_ref=parsed.head_ref,
                check_commands=parsed.check_commands,
                confirm_check_commands=parsed.confirm_check_commands,
                check_timeout_seconds=parsed.check_timeout_seconds,
            )
        )
        return result.to_dict()
