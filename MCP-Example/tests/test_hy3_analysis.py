"""Tests for deterministic analysis and the Hy3 client wrapper."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest

from hy3_population_mcp.analytics import (
    analyze_population_trend,
    compare_population_regions,
)
from hy3_population_mcp.exceptions import Hy3ConfigurationError, ToolInputError
from hy3_population_mcp.hy3_client import Hy3Client
from hy3_population_mcp.prompts import build_comparison_messages, build_trend_messages
from hy3_population_mcp.settings import Hy3Settings
from hy3_population_mcp.tools.analysis import (
    analyze_population_trend_with_hy3,
    compare_population_regions_with_hy3,
)


class FakeCompletions:
    def __init__(self, content: str) -> None:
        self.content = content
        self.calls: list[dict] = []

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=self.content))]
        )


class FakeOpenAI:
    def __init__(self, content: str) -> None:
        self.chat = SimpleNamespace(completions=FakeCompletions(content))


def make_client(content: str) -> Hy3Client:
    return Hy3Client(Hy3Settings(api_key="test-key"), client=FakeOpenAI(content))


def test_compare_calculates_rankings_locally(catalog) -> None:
    result = compare_population_regions(
        catalog,
        regions=["北京", "广东", "黑龙江"],
        metrics=["natural_growth_rate"],
        year=2024,
    )

    assert result["facts"]["series_type"] == "yearbook_snapshot"
    ranking = result["facts"]["rankings"]["natural_growth_rate"]
    assert ranking[0]["region"] == "广东"
    assert result["facts"]["differences"]["natural_growth_rate"]["unit"] == "‰"


def test_urbanization_trend_defaults_to_revised_series(catalog) -> None:
    result = analyze_population_trend(
        catalog,
        region="广东",
        metrics=["urban_share"],
        start_year=2015,
        end_year=2024,
    )

    assert result["facts"]["series_type"] == "urbanization_revised_series"
    assert result["facts"]["trends"]["urban_share"]["available_years"] == list(range(2015, 2025))
    assert result["chart"]["type"] == "line"


def test_hy3_client_sends_expected_request() -> None:
    fake = FakeOpenAI('{"summary":"ok","key_findings":["x"],"caveats":[]}')
    client = Hy3Client(Hy3Settings(api_key="test-key"), client=fake)

    result = asyncio.run(client.complete_json([{"role": "user", "content": "hello"}]))

    assert result["summary"] == "ok"
    call = fake.chat.completions.calls[0]
    assert call["model"] == "hy3"
    assert call["extra_body"]["chat_template_kwargs"]["reasoning_effort"] == "high"


def test_hy3_client_rejects_missing_key() -> None:
    client = Hy3Client(Hy3Settings(api_key=None), client=FakeOpenAI("{}"))

    with pytest.raises(Hy3ConfigurationError, match="HY3_API_KEY"):
        asyncio.run(client.complete([{"role": "user", "content": "hello"}]))


def test_hy3_client_preserves_non_json_text() -> None:
    client = make_client("plain answer")

    result = asyncio.run(client.complete_json([{"role": "user", "content": "hello"}]))

    assert result["summary"] == "plain answer"
    assert result["caveats"]


def test_analysis_tools_add_hy3_result(catalog) -> None:
    client = make_client('{"summary":"stable trend","key_findings":["finding"],"caveats":[]}')

    comparison = asyncio.run(
        compare_population_regions_with_hy3(
            catalog,
            client,
            regions=["北京", "广东"],
            metrics=["urban_share"],
            year=2024,
            focus="compare",
        )
    )
    trend = asyncio.run(
        analyze_population_trend_with_hy3(
            catalog,
            client,
            region="广东",
            metrics=["urban_share"],
            start_year=2015,
            end_year=2024,
        )
    )

    assert comparison["analysis"]["summary"] == "stable trend"
    assert trend["analysis"]["key_findings"] == ["finding"]


def test_prompt_contains_trusted_context() -> None:
    context = {"facts": {"value": 1}}

    comparison = build_comparison_messages(context, focus="why")
    trend = build_trend_messages(context, question="what changed")

    assert "trusted" in comparison[0]["content"].lower()
    assert '"value": 1' in comparison[1]["content"]
    assert "why" in comparison[1]["content"]
    assert "what changed" in trend[1]["content"]


def test_analysis_tool_rejects_oversized_question(catalog) -> None:
    client = make_client("{}")

    with pytest.raises(ToolInputError, match="500"):
        asyncio.run(
            analyze_population_trend_with_hy3(
                catalog,
                client,
                region="广东",
                metrics=["urban_share"],
                start_year=2015,
                end_year=2024,
                question="x" * 501,
            )
        )
