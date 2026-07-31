"""
个性化推荐模块 —— 需求 2 的核心实现。

流程：
1. 从 history_store 读取用户历史阅读/分类数据
2. 自动生成搜索关键词，调用 search_web 获取最新网页
3. 调用 Hy3 结合历史兴趣 + 最新搜索结果，生成推荐列表
"""

from __future__ import annotations

import json
from typing import Any

from hy3_research_mcp.history_store import (
    build_search_queries_from_history,
    get_interest_profile,
)
from hy3_research_mcp.hy3_client import Hy3Client
from hy3_research_mcp.search import format_search_results, search_web


async def fetch_latest_web_results(max_queries: int = 3, results_per_query: int = 3) -> str:
    """
    根据用户历史兴趣，自动搜索最新网页。

    Args:
        max_queries: 最多发起几次搜索（避免过多网络请求）
        results_per_query: 每次搜索取几条结果

    Returns:
        合并后的搜索结果文本，供 Hy3 推荐时使用
    """
    queries = build_search_queries_from_history(max_queries=max_queries)

    if not queries:
        return "（暂无历史记录，无法生成个性化搜索关键词）"

    all_parts: list[str] = []
    for q in queries:
        try:
            results = await search_web(q, max_results=results_per_query)
            all_parts.append(f"### 搜索: {q}\n{format_search_results(results)}")
        except Exception as exc:
            all_parts.append(f"### 搜索: {q}\n（搜索失败: {exc}）")

    return "\n\n".join(all_parts)


def generate_recommendations(
    hy3: Hy3Client,
    latest_web_context: str,
    max_items: int = 5,
) -> str:
    """
    结合历史兴趣画像 + 最新网页，用 Hy3 生成推荐。

    Args:
        hy3: Hy3 客户端
        latest_web_context: fetch_latest_web_results 的输出
        max_items: 推荐条目数量

    Returns:
        格式化推荐文本（Markdown）
    """
    profile = get_interest_profile()

    if profile["total_views"] == 0:
        return (
            "暂无阅读历史。请先使用 `read_and_classify_document` 阅读并分类至少一篇文档，"
            "然后再调用本工具获取个性化推荐。"
        )

    system = (
        "你是个性化研究推荐助手。根据用户的阅读历史和最新网页搜索结果，"
        f"推荐 {max_items} 条用户可能感兴趣的最新内容。\n"
        "每条推荐包含：标题、推荐理由（关联用户历史兴趣）、来源 URL。\n"
        "输出 Markdown 列表格式。"
    )

    user = (
        f"## 用户兴趣画像\n"
        f"- 分类统计: {json.dumps(profile['categories'], ensure_ascii=False)}\n"
        f"- 高频标签: {', '.join(profile['top_tags'])}\n"
        f"- 最近关注: {'; '.join(profile['recent_topics'])}\n\n"
        f"## 最新网页搜索结果\n{latest_web_context}\n\n"
        f"请给出 {max_items} 条个性化推荐。"
    )

    return hy3.chat(system, user, reasoning_effort="low")  # type: ignore[arg-type]


async def run_full_recommendation_pipeline(
    hy3: Hy3Client,
    max_items: int = 5,
) -> dict[str, Any]:
    """
    需求 2 的完整流水线：历史 → 搜索 → 推荐。

    Returns:
        结构化结果，包含兴趣画像、搜索内容、最终推荐
    """
    profile = get_interest_profile()
    latest_web = await fetch_latest_web_results()
    recommendations = generate_recommendations(hy3, latest_web, max_items=max_items)

    return {
        "interest_profile": profile,
        "search_queries_used": build_search_queries_from_history(),
        "latest_web_results": latest_web,
        "recommendations": recommendations,
    }
