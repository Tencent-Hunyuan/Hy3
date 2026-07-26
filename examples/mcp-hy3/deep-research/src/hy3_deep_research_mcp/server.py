from typing import Annotated

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from .models import SearchResult
from .research import analyze_sources as perform_source_analysis
from .research import create_research_plan, run_deep_research
from .search import search_web as perform_web_search

mcp = FastMCP("hy3-deep-research")


@mcp.tool()
async def search_web(
    query: Annotated[str, Field(description="需要搜索的研究问题")],
    max_results: Annotated[
        int, Field(description="返回的搜索结果数量", ge=1, le=10)
    ] = 5,
    region: Annotated[str, Field(description="搜索区域")] = "cn-zh",
) -> dict[str, object]:
    """返回来自互联网的结构化搜索结果。"""
    response = await perform_web_search(query, max_results, region)
    return response.model_dump(mode="json")


@mcp.tool()
async def plan_research(
    topic: Annotated[str, Field(description="需要研究的主题或问题")],
    max_queries: Annotated[
        int,
        Field(ge=2, le=8, description="最多生成多少个搜索查询"),
    ] = 5,
    language: Annotated[
        str,
        Field(description="计划的输出语言，例如 zh-CN 或 en-US"),
    ] = "zh-CN",
) -> dict[str, object]:
    """创建一个研究计划。"""
    response = await create_research_plan(topic, max_queries, language)
    return response.model_dump(mode="json")


@mcp.tool()
async def analyze_sources(
    topic: Annotated[str, Field(description="需要研究的主题或问题")],
    sources: Annotated[
        list[SearchResult],
        Field(
            min_length=1,
            max_length=20,
            description="待分析的搜索来源",
        ),
    ],
    language: Annotated[
        str,
        Field(description="分析的输出语言"),
    ] = "zh-CN",
) -> dict[str, object]:
    """使用Hy3分析来源。"""
    analysis = await perform_source_analysis(topic, sources, language)
    return analysis.model_dump(mode="json")


@mcp.tool()
async def deep_research(
    topic: Annotated[str, Field(description="需要深度研究的主题")],
    max_queries: Annotated[
        int,
        Field(ge=2, le=5, description="Hy3 生成的搜索查询数量"),
    ] = 3,
    results_per_query: Annotated[
        int,
        Field(ge=1, le=5, description="每个查询返回的搜索结果数量"),
    ] = 3,
    region: Annotated[
        str,
        Field(description="搜索区域，例如 cn-zh 或 us-en"),
    ] = "cn-zh",
    language: Annotated[
        str,
        Field(description="报告输出语言"),
    ] = "zh-CN",
) -> dict[str, object]:
    """规划并执行搜索，使用 Hy3 生成带来源引用的研究报告。"""
    report = await run_deep_research(
        topic=topic,
        max_queries=max_queries,
        results_per_query=results_per_query,
        region=region,
        language=language,
    )
    return report.model_dump(mode="json")


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
