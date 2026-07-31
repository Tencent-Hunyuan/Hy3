"""MCP handler for the complete constrained implementation tool."""

from __future__ import annotations

import re
from typing import Annotated, Any

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from hy3_dev_mcp.config import Settings
from hy3_dev_mcp.features.constrained_implementation.contract_store import (
    ContractStore,
)
from hy3_dev_mcp.features.constrained_implementation.hy3_implementation import (
    Hy3ImplementationAnalyzer,
)
from hy3_dev_mcp.features.constrained_implementation.request_parser import (
    parse_implementation_request,
)
from hy3_dev_mcp.features.constrained_implementation.schemas import (
    ImplementationRequest,
)
from hy3_dev_mcp.features.constrained_implementation.service import (
    ConstrainedImplementationService,
)


_GENERIC_IMPLEMENTATION_CALL_PATTERN = re.compile(
    r"^\s*(?:请|帮我|现在|直接)?\s*"
    r"(?:调用|使用|运行|执行)?\s*"
    r"(?:mcp\s*的?\s*)?"
    r"(?:tool\s*2|工具\s*[二2]|implement[_ -]?with[_ -]?constraints|"
    r"约束守护式代码实现助手)"
    r"\s*(?:吧|一下|即可|就行)?\s*[。.!！?？]*\s*$",
    re.IGNORECASE,
)


def register_constrained_implementation(server: FastMCP) -> None:
    """Register the full compile-confirm-implement-verify workflow."""
    contract_store = ContractStore()

    @server.tool(
        name="implement_with_constraints",
        title="约束守护式代码实现助手",
        description="把开发需求编译成可确认契约，确认后按约束生成代码并自检。",
    )
    def implement_with_constraints(
        request: Annotated[
            str,
            Field(
                description=(
                    "用户的自然语言开发需求或确认执行指令。Agent 必须从对话中自动提取，"
                    "用户不需要手写 JSON。若用户确认执行，应把上一轮返回的 contract_id "
                    "和确认语义一起放进这里。"
                )
            ),
        ],
    ) -> dict[str, Any]:
        """Compile or execute one confirmed constraint-governed code change."""
        if _is_generic_implementation_call(request):
            return {
                "status": "clarification_required",
                "message": (
                    "请告诉我需要实现的具体功能和限制；"
                    "只说调用 Tool2 还没有可执行的开发需求。"
                ),
                "required_input": "implementation_request",
            }
        parsed = parse_implementation_request(request)
        if parsed.contract_id and not parsed.confirm:
            return {
                "status": "confirmation_required",
                "contract_id": parsed.contract_id,
                "message": (
                    "该变更契约仍在等待明确确认。请在下一次调用中携带同一个 "
                    "contract_id，并明确说明“确认执行”；未确认前不会写入项目文件。"
                ),
            }
        settings = Settings.from_environment(require_hy3=True)
        analyzer = Hy3ImplementationAnalyzer(
            api_key=settings.hy3_api_key or "",
            base_url=settings.hy3_base_url,
            model=settings.hy3_model,
            timeout_seconds=settings.hy3_timeout_seconds,
        )
        service = ConstrainedImplementationService(
            analyzer=analyzer,
            contract_store=contract_store,
        )
        result = service.handle(
            ImplementationRequest(
                request=parsed.request,
                project_path=parsed.project_path,
                constraints=parsed.constraints,
                contract_id=parsed.contract_id,
                confirm=parsed.confirm,
                smoke_test_command=parsed.smoke_test_command,
                expected_output_paths=parsed.expected_output_paths,
                expected_output_text=parsed.expected_output_text,
            )
        )
        return result.to_dict()


def _is_generic_implementation_call(request: str) -> bool:
    return not request.strip() or bool(
        _GENERIC_IMPLEMENTATION_CALL_PATTERN.fullmatch(request)
    )
