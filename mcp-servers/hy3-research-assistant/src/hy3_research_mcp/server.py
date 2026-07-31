"""Hy3 Deep Research Assistant MCP Server."""

from __future__ import annotations

import asyncio
import json
import sys
from typing import Literal

from mcp.server.fastmcp import FastMCP

from hy3_research_mcp.classifier import classify_document_content
from hy3_research_mcp.file_utils import read_document as read_local_document
from hy3_research_mcp.history_store import append_document_view, get_all_records, get_interest_profile
from hy3_research_mcp.hy3_client import Hy3Client
from hy3_research_mcp.recommender import run_full_recommendation_pipeline
from hy3_research_mcp.search import format_search_results
from hy3_research_mcp.search import search_web as do_web_search

mcp = FastMCP(
    "hy3-research-assistant",
    instructions=(
        "Deep research assistant powered by Tencent Hy3. "
        "Use search_web to gather sources, read_document for local files, "
        "read_and_classify_document to track user reading history, "
        "get_personalized_recommendations for latest web suggestions based on history, "
        "deep_analyze for Hy3-powered analysis, and synthesize_report for final reports."
    ),
)

_hy3: Hy3Client | None = None


def get_hy3() -> Hy3Client:
    global _hy3
    if _hy3 is None:
        _hy3 = Hy3Client()
    return _hy3


@mcp.tool()
async def search_web(query: str, max_results: int = 5) -> str:
    """Search the web for information related to a research topic.

    Uses DuckDuckGo (no API key required). Returns titles, snippets, and URLs.

    Args:
        query: Search keywords or research question.
        max_results: Maximum number of results to return (1-10, default 5).
    """
    max_results = max(1, min(max_results, 10))
    try:
        results = await do_web_search(query, max_results=max_results)
        return format_search_results(results)
    except Exception as exc:
        return f"Search error: {exc}. You can still use deep_analyze with manually provided context."


@mcp.tool()
def read_document(file_path: str, max_chars: int = 50000) -> str:
    """Read a local document to use as research context.

    Supports .txt, .md, .csv, .json, .py, .yaml, .html, .xml files.
    Optionally restricted by HY3_ALLOWED_ROOTS environment variable.

    Args:
        file_path: Absolute or relative path to the document.
        max_chars: Maximum characters to read (default 50000).
    """
    try:
        content = read_local_document(file_path, max_chars=max_chars)
        return f"--- File: {file_path} ---\n{content}"
    except (FileNotFoundError, PermissionError, ValueError) as exc:
        return f"Error reading file: {exc}"


@mcp.tool()
def read_and_classify_document(
    file_path: str,
    max_chars: int = 50000,
    reasoning_effort: Literal["no_think", "low", "high"] = "low",
) -> str:
    """Read a document, classify it with Hy3, and save to user reading history.

    【需求 1】每次用户查看文档时：
    1. 读取本地文件
    2. 调用 Hy3 自动分类（category / tags / summary）
    3. 写入本地历史 JSON，供后续推荐使用

    Args:
        file_path: Path to the document (.txt/.md/.csv/.json etc.).
        max_chars: Maximum characters to read.
        reasoning_effort: Hy3 reasoning depth for classification (default 'low').
    """
    try:
        # Step 1: 读取文档内容
        content = read_local_document(file_path, max_chars=max_chars)

        # Step 2: 调用 Hy3 进行分类（需求 1 核心）
        try:
            classification = classify_document_content(
                get_hy3(), file_path, content, reasoning_effort=reasoning_effort
            )
        except Exception as exc:
            classification = {"category": "其他", "tags": [], "summary": f"分类失败: {exc}"}

        # Step 3: 持久化到历史记录，供需求 2 使用
        record = append_document_view(
            file_path=file_path,
            classification=classification,
            content_preview=content,
        )

        # Step 4: 返回文档内容 + 分类结果
        return (
            f"--- File: {file_path} ---\n{content[:2000]}\n\n"
            f"--- Classification ---\n"
            f"Category: {record['category']}\n"
            f"Tags: {', '.join(record['tags'])}\n"
            f"Summary: {record['summary']}\n"
            f"Saved to history (record #{record['id']})"
        )
    except (FileNotFoundError, PermissionError, ValueError) as exc:
        return f"Error reading file: {exc}"


@mcp.tool()
def get_reading_history(limit: int = 20) -> str:
    """Get the user's document reading and classification history.

    查看用户历史阅读记录，包括每次查看的时间、分类、标签。

    Args:
        limit: Maximum number of recent records to return (default 20).
    """
    records = get_all_records(limit=max(1, min(limit, 100)))
    if not records:
        return "暂无阅读历史。请先使用 read_and_classify_document 阅读文档。"

    lines = [f"共 {len(records)} 条最近记录：\n"]
    for rec in records:
        lines.append(f"#{rec['id']} [{rec['viewed_at'][:19]}]")
        lines.append(f"  文件: {rec['file_path']}")
        lines.append(f"  分类: {rec['category']}")
        lines.append(f"  标签: {', '.join(rec['tags'])}")
        lines.append(f"  摘要: {rec['summary']}")
        lines.append("")
    return "\n".join(lines)


@mcp.tool()
async def get_personalized_recommendations(max_items: int = 5) -> str:
    """Recommend latest web content based on user's reading history.

    【需求 2】每次用户使用时：
    1. 读取历史分类数据，构建兴趣画像
    2. 自动生成搜索关键词，搜索最新网页
    3. 调用 Hy3 结合历史 + 最新结果，输出个性化推荐

    Args:
        max_items: Number of recommendations to generate (1-10, default 5).
    """
    max_items = max(1, min(max_items, 10))
    try:
        result = await run_full_recommendation_pipeline(get_hy3(), max_items=max_items)
        return json.dumps(result, ensure_ascii=False, indent=2)
    except Exception as exc:
        return f"Recommendation error: {exc}"


@mcp.tool()
def get_interest_summary() -> str:
    """Show aggregated user interest profile from reading history.

    展示从历史记录聚合出的兴趣画像（分类统计、高频标签），
    可用于调试推荐逻辑。

    Returns:
        JSON string with categories, top_tags, recent_topics, total_views.
    """
    profile = get_interest_profile()
    return json.dumps(profile, ensure_ascii=False, indent=2)


@mcp.tool()
def deep_analyze(
    topic: str,
    context: str = "",
    reasoning_effort: Literal["no_think", "low", "high"] = "high",
) -> str:
    """Perform deep analysis on a research topic using Hy3.

    Combines your topic with optional context (search results, documents, notes)
    and returns structured insights, key findings, and open questions.

    Args:
        topic: The research question or topic to analyze.
        context: Supporting material — search results, document excerpts, data, etc.
        reasoning_effort: Hy3 reasoning depth — 'high' for complex topics (default).
    """
    system = (
        "You are an expert research analyst. Analyze the given topic thoroughly. "
        "Structure your response with:\n"
        "1. **Executive Summary** (2-3 sentences)\n"
        "2. **Key Findings** (bullet points with evidence)\n"
        "3. **Analysis** (deeper reasoning and connections)\n"
        "4. **Open Questions & Gaps** (what remains unclear)\n"
        "5. **Recommended Next Steps**\n\n"
        "Be precise. Distinguish facts from inference. Cite sources when context is provided."
    )
    user_parts = [f"## Research Topic\n{topic}"]
    if context.strip():
        user_parts.append(f"## Context & Sources\n{context}")
    user_parts.append("Provide a thorough deep analysis.")

    try:
        return get_hy3().chat(system, "\n\n".join(user_parts), reasoning_effort=reasoning_effort)
    except Exception as exc:
        return f"Hy3 API error: {exc}"


@mcp.tool()
def synthesize_report(
    topic: str,
    findings: str,
    report_format: Literal["brief", "detailed", "executive"] = "detailed",
    reasoning_effort: Literal["no_think", "low", "high"] = "high",
) -> str:
    """Generate a polished research report from gathered findings using Hy3.

    Takes a topic and collected findings (from search, documents, analysis)
    and produces a well-structured final report.

    Args:
        topic: The research subject.
        findings: All collected information — search results, analysis, notes.
        report_format: Output style — 'brief' (~500 words), 'detailed' (~1500 words), or 'executive' (summary for decision-makers).
        reasoning_effort: Hy3 reasoning depth (default 'high').
    """
    format_guide = {
        "brief": "Write a concise report (~500 words) with summary, 3-5 key points, and conclusion.",
        "detailed": (
            "Write a comprehensive report (~1500 words) with: Abstract, Background, "
            "Methodology, Findings, Discussion, Conclusion, and References."
        ),
        "executive": (
            "Write an executive brief for decision-makers: Problem Statement, "
            "Key Insights (max 5 bullets), Risk Assessment, and Recommended Actions."
        ),
    }

    system = (
        "You are a professional research report writer. "
        f"{format_guide[report_format]}\n"
        "Use clear headings, maintain logical flow, and distinguish verified facts from analysis."
    )
    user = f"## Topic\n{topic}\n\n## Raw Findings\n{findings}\n\nSynthesize into a final report."

    try:
        return get_hy3().chat(system, user, reasoning_effort=reasoning_effort)
    except Exception as exc:
        return f"Hy3 API error: {exc}"


@mcp.tool()
async def research_pipeline(
    topic: str,
    local_files: str = "",
    report_format: Literal["brief", "detailed", "executive"] = "detailed",
) -> str:
    """End-to-end research pipeline: search → analyze → report (all-in-one).

    Automatically searches the web, optionally reads local files, runs Hy3 deep analysis,
    and generates a final report. Best for quick one-shot research tasks.

    Args:
        topic: Research question or topic.
        local_files: Comma-separated paths to local documents (optional).
        report_format: Final report style — 'brief', 'detailed', or 'executive'.
    """
    parts: list[str] = []

    try:
        search_results = await do_web_search(topic, max_results=5)
    except Exception as exc:
        search_results = []
        parts.append(f"## Web Search Results\nSearch unavailable: {exc}")
    else:
        parts.append(f"## Web Search Results\n{format_search_results(search_results)}")

    if local_files.strip():
        file_contents = []
        for path in local_files.split(","):
            path = path.strip()
            if path:
                try:
                    file_contents.append(read_local_document(path))
                except (FileNotFoundError, PermissionError, ValueError) as exc:
                    file_contents.append(f"[Error reading {path}: {exc}]")
        parts.append(f"## Local Documents\n" + "\n---\n".join(file_contents))

    context = "\n\n".join(parts)

    analysis = get_hy3().chat(
        "You are a research analyst. Provide structured key findings from the context.",
        f"Topic: {topic}\n\nContext:\n{context}\n\nList the most important findings.",
        reasoning_effort="high",
    )

    report = get_hy3().chat(
        "You are a professional report writer.",
        f"Topic: {topic}\n\nFindings:\n{analysis}\n\nContext:\n{context}\n\nWrite a {report_format} research report.",
        reasoning_effort="high",
    )

    return json.dumps(
        {
            "topic": topic,
            "search_summary": format_search_results(search_results),
            "analysis": analysis,
            "report": report,
        },
        ensure_ascii=False,
        indent=2,
    )


def main() -> None:
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
