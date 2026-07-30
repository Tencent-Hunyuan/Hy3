"""Hy3-backed analysis tool operations."""

from __future__ import annotations

from typing import Any

from ..analytics import analyze_population_trend, compare_population_regions
from ..data_loader import PopulationDataCatalog
from ..exceptions import ToolInputError
from ..hy3_client import Hy3Client
from ..prompts import build_comparison_messages, build_trend_messages


def _validate_effort(reasoning_effort: str | None) -> None:
    if reasoning_effort is not None and reasoning_effort not in {
        "no_think",
        "low",
        "medium",
        "high",
    }:
        raise ToolInputError("reasoning_effort must be one of: no_think, low, medium, high.")


async def compare_population_regions_with_hy3(
    catalog: PopulationDataCatalog,
    hy3_client: Hy3Client,
    regions: list[str],
    metrics: list[str],
    year: int,
    focus: str | None = None,
    reasoning_effort: str | None = None,
    series_type: str | None = None,
) -> dict[str, Any]:
    """Calculate region differences locally and ask Hy3 to interpret them."""

    if focus is not None and len(focus) > 500:
        raise ToolInputError("focus must be at most 500 characters.")
    _validate_effort(reasoning_effort)
    facts = compare_population_regions(
        catalog,
        regions=regions,
        metrics=metrics,
        year=year,
        series_type=series_type,
    )
    analysis = await hy3_client.complete_json(
        build_comparison_messages(facts, focus=focus),
        reasoning_effort=reasoning_effort,
    )
    return {**facts, "analysis": analysis, "focus": focus}


async def analyze_population_trend_with_hy3(
    catalog: PopulationDataCatalog,
    hy3_client: Hy3Client,
    region: str,
    metrics: list[str],
    start_year: int,
    end_year: int,
    question: str | None = None,
    chart_type: str = "auto",
    reasoning_effort: str | None = None,
    series_type: str | None = None,
) -> dict[str, Any]:
    """Calculate a trend locally and ask Hy3 to explain it."""

    if question is not None and len(question) > 500:
        raise ToolInputError("question must be at most 500 characters.")
    _validate_effort(reasoning_effort)
    facts = analyze_population_trend(
        catalog,
        region=region,
        metrics=metrics,
        start_year=start_year,
        end_year=end_year,
        series_type=series_type,
        chart_type=chart_type,
    )
    analysis = await hy3_client.complete_json(
        build_trend_messages(facts, question=question),
        reasoning_effort=reasoning_effort,
    )
    return {**facts, "analysis": analysis, "question": question}
