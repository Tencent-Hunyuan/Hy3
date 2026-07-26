import json

import pytest

from hy3_deep_research_mcp.models import SearchResponse, SearchResult
from hy3_deep_research_mcp.research import (
    analyze_sources,
    create_research_plan,
    run_deep_research,
)


class FakeHy3Client:
    def __init__(self, response: str | list[str]) -> None:
        self._responses = [response] if isinstance(response, str) else list(response)
        self._index = 0

    async def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        reasoning_effort: str = "high",
    ) -> str:
        if self._index >= len(self._responses):
            raise RuntimeError("No more fake Hy3 responses")
        value = self._responses[self._index]
        self._index += 1
        return value


@pytest.mark.asyncio
async def test_create_research_plan_limits_queries() -> None:
    response = json.dumps(
        {
            "topic": "测试主题",
            "research_goal": "测试目标",
            "search_queries": ["q1", "q2", "q3", "q4"],
            "analysis_dimensions": ["技术", "成本"],
        },
        ensure_ascii=False,
    )

    plan = await create_research_plan(
        topic="测试主题",
        max_queries=2,
        client=FakeHy3Client(response),
    )

    assert plan.search_queries == ["q1", "q2"]


@pytest.mark.asyncio
async def test_create_research_plan_rejects_invalid_json() -> None:
    with pytest.raises(RuntimeError, match="Invalid research plan"):
        await create_research_plan(
            topic="测试主题",
            client=FakeHy3Client("这不是 JSON"),
        )


@pytest.mark.asyncio
async def test_analyze_sources_rejects_unknown_source() -> None:
    response = json.dumps(
        {
            "topic": "测试主题",
            "executive_summary": "测试摘要",
            "findings": [
                {
                    "claim": "没有真实来源支持的结论",
                    "source_ids": ["S999"],
                    "confidence": "high",
                }
            ],
            "contradictions": [],
            "knowledge_gaps": [],
        },
        ensure_ascii=False,
    )

    sources = [
        SearchResult(
            source_id="S1",
            title="真实来源",
            url="https://example.com",
            snippet="真实摘要",
        )
    ]

    with pytest.raises(RuntimeError, match="unknown sources"):
        await analyze_sources(
            topic="测试主题",
            sources=sources,
            client=FakeHy3Client(response),
        )


@pytest.mark.asyncio
async def test_run_deep_research_deduplicates_and_renumbers_sources(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    plan_response = json.dumps(
        {
            "topic": "测试主题",
            "research_goal": "测试目标",
            "search_queries": ["q1", "q2"],
            "analysis_dimensions": ["技术"],
        },
        ensure_ascii=False,
    )
    analysis_response = json.dumps(
        {
            "topic": "测试主题",
            "executive_summary": "测试摘要",
            "findings": [
                {
                    "claim": "基于来源的发现",
                    "source_ids": ["S1", "S3"],
                    "confidence": "medium",
                }
            ],
            "contradictions": [],
            "knowledge_gaps": ["需要更多官方文档"],
        },
        ensure_ascii=False,
    )

    async def fake_search_web(
        query: str,
        max_results: int = 5,
        region: str = "cn-zh",
    ) -> SearchResponse:
        if query == "q1":
            return SearchResponse(
                query=query,
                results=[
                    SearchResult(
                        source_id="X1",
                        title="来源 A",
                        url="https://example.com/a/",
                        snippet="摘要 A",
                    ),
                    SearchResult(
                        source_id="X2",
                        title="来源 B",
                        url="https://example.com/b",
                        snippet="摘要 B",
                    ),
                ],
            )
        return SearchResponse(
            query=query,
            results=[
                SearchResult(
                    source_id="Y1",
                    title="重复来源 A",
                    url="https://example.com/a",
                    snippet="重复摘要 A",
                ),
                SearchResult(
                    source_id="Y2",
                    title="来源 C",
                    url="https://example.com/c",
                    snippet="摘要 C",
                ),
            ],
        )

    monkeypatch.setattr(
        "hy3_deep_research_mcp.research.search_web",
        fake_search_web,
    )

    report = await run_deep_research(
        topic="测试主题",
        max_queries=2,
        results_per_query=2,
        client=FakeHy3Client([plan_response, analysis_response]),
    )

    assert [source.source_id for source in report.sources] == ["S1", "S2", "S3"]
    assert [source.url for source in report.sources] == [
        "https://example.com/a/",
        "https://example.com/b",
        "https://example.com/c",
    ]
    assert report.failed_queries == []
    assert report.analysis.findings[0].source_ids == ["S1", "S3"]
