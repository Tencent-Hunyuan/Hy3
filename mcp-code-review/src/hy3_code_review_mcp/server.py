from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.types import TextContent, Tool

from hy3_code_review_mcp.core import (
    collect_git_diff as collect_git_diff_core,
    explain_review_finding as explain_review_finding_core,
    generate_review_report as generate_review_report_core,
    review_diff_with_hy3 as review_diff_with_hy3_core,
)


TOOLS: list[Tool] = [
    Tool(
        name="collect_git_diff",
        description=(
            "Read a git diff from a local repository. Use this before review_diff_with_hy3 "
            "when the client has a checkout on disk."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "repo_path": {
                    "type": "string",
                    "description": "Path to the local git repository or a directory inside it.",
                },
                "base_ref": {
                    "type": "string",
                    "description": "Optional base ref. If target_ref is also set, diff base_ref...target_ref.",
                },
                "target_ref": {
                    "type": "string",
                    "description": "Optional target ref used with base_ref.",
                },
                "staged": {
                    "type": "boolean",
                    "description": "When true, collect staged changes instead of the working tree diff.",
                    "default": False,
                },
                "max_chars": {
                    "type": "integer",
                    "description": "Maximum diff characters returned to the MCP client.",
                    "default": 80000,
                    "minimum": 1000,
                    "maximum": 200000,
                },
            },
            "required": ["repo_path"],
        },
    ),
    Tool(
        name="review_diff_with_hy3",
        description=(
            "Ask Hy3 to review a diff and return actionable findings grouped by severity, "
            "including missing tests and a suggested next patch."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "diff": {
                    "type": "string",
                    "description": "Unified diff text to review.",
                },
                "project_context": {
                    "type": "string",
                    "description": "Optional repository, module, or product context.",
                },
                "focus": {
                    "type": "string",
                    "description": "Review focus areas, such as correctness, security, API compatibility, or tests.",
                    "default": "correctness, security, tests, maintainability",
                },
                "reasoning": {
                    "type": "string",
                    "enum": ["no_think", "low", "high"],
                    "description": "Hy3 reasoning effort.",
                    "default": "high",
                },
            },
            "required": ["diff"],
        },
    ),
    Tool(
        name="explain_review_finding",
        description=(
            "Ask Hy3 to explain one review finding, including why it matters, how to verify it, "
            "and the smallest reasonable fix."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "finding": {
                    "type": "string",
                    "description": "A single review finding or reviewer comment.",
                },
                "diff_context": {
                    "type": "string",
                    "description": "Optional diff hunk or nearby code context.",
                },
                "audience": {
                    "type": "string",
                    "description": "Target audience for the explanation.",
                    "default": "developer",
                },
                "reasoning": {
                    "type": "string",
                    "enum": ["no_think", "low", "high"],
                    "description": "Hy3 reasoning effort.",
                    "default": "no_think",
                },
            },
            "required": ["finding"],
        },
    ),
    Tool(
        name="generate_review_report",
        description=(
            "Ask Hy3 to turn review findings into a concise Markdown report for a pull request author."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "review_findings": {
                    "type": "string",
                    "description": "Raw review findings to synthesize.",
                },
                "diff_summary": {
                    "type": "string",
                    "description": "Optional summary of the changed code.",
                },
                "project_context": {
                    "type": "string",
                    "description": "Optional repository, module, or product context.",
                },
                "reasoning": {
                    "type": "string",
                    "enum": ["no_think", "low", "high"],
                    "description": "Hy3 reasoning effort.",
                    "default": "low",
                },
            },
            "required": ["review_findings"],
        },
    ),
]


async def _handle_call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    try:
        if name == "collect_git_diff":
            result = collect_git_diff_core(
                repo_path=arguments["repo_path"],
                base_ref=arguments.get("base_ref"),
                target_ref=arguments.get("target_ref"),
                staged=arguments.get("staged", False),
                max_chars=arguments.get("max_chars", 80000),
            )
        elif name == "review_diff_with_hy3":
            result = review_diff_with_hy3_core(
                diff=arguments["diff"],
                project_context=arguments.get("project_context", ""),
                focus=arguments.get("focus", "correctness, security, tests, maintainability"),
                reasoning=arguments.get("reasoning", "high"),
            )
        elif name == "explain_review_finding":
            result = explain_review_finding_core(
                finding=arguments["finding"],
                diff_context=arguments.get("diff_context", ""),
                audience=arguments.get("audience", "developer"),
                reasoning=arguments.get("reasoning", "no_think"),
            )
        elif name == "generate_review_report":
            result = generate_review_report_core(
                review_findings=arguments["review_findings"],
                diff_summary=arguments.get("diff_summary", ""),
                project_context=arguments.get("project_context", ""),
                reasoning=arguments.get("reasoning", "low"),
            )
        else:
            result = f"Unknown tool: {name}"
    except Exception as exc:  # noqa: BLE001 - MCP clients should receive a readable tool error.
        result = f"Tool error: {exc}"
    return [TextContent(type="text", text=result)]


mcp = FastMCP("hy3-code-review")
server = mcp


@mcp.tool(
    description=(
        "Read a git diff from a local repository. Use this before review_diff_with_hy3 "
        "when the client has a checkout on disk."
    )
)
def collect_git_diff(
    repo_path: str,
    base_ref: str | None = None,
    target_ref: str | None = None,
    staged: bool = False,
    max_chars: int = 80000,
) -> str:
    return collect_git_diff_core(
        repo_path=repo_path,
        base_ref=base_ref,
        target_ref=target_ref,
        staged=staged,
        max_chars=max_chars,
    )


@mcp.tool(
    description=(
        "Ask Hy3 to review a diff and return actionable findings grouped by severity, "
        "including missing tests and a suggested next patch."
    )
)
def review_diff_with_hy3(
    diff: str,
    project_context: str = "",
    focus: str = "correctness, security, tests, maintainability",
    reasoning: str = "high",
) -> str:
    return review_diff_with_hy3_core(
        diff=diff,
        project_context=project_context,
        focus=focus,
        reasoning=reasoning,
    )


@mcp.tool(
    description=(
        "Ask Hy3 to explain one review finding, including why it matters, how to verify it, "
        "and the smallest reasonable fix."
    )
)
def explain_review_finding(
    finding: str,
    diff_context: str = "",
    audience: str = "developer",
    reasoning: str = "no_think",
) -> str:
    return explain_review_finding_core(
        finding=finding,
        diff_context=diff_context,
        audience=audience,
        reasoning=reasoning,
    )


@mcp.tool(description="Ask Hy3 to turn review findings into a concise Markdown report for a pull request author.")
def generate_review_report(
    review_findings: str,
    diff_summary: str = "",
    project_context: str = "",
    reasoning: str = "low",
) -> str:
    return generate_review_report_core(
        review_findings=review_findings,
        diff_summary=diff_summary,
        project_context=project_context,
        reasoning=reasoning,
    )


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
