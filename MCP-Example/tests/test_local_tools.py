"""Tests for local MCP tool operations."""

from __future__ import annotations

import pytest

from hy3_population_mcp.exceptions import ToolInputError
from hy3_population_mcp.tools.local import (
    list_population_datasets,
    query_population_data,
)


def test_list_datasets_without_api_key(catalog) -> None:
    result = list_population_datasets(catalog)

    assert len(result["regions"]) == 32
    assert {item["name"] for item in result["metrics"]} >= {
        "urban_share",
        "natural_growth_rate",
    }
    assert result["selected_metric"] is None


def test_list_datasets_filters_metric_and_region(catalog) -> None:
    result = list_population_datasets(catalog, metric="urban_share", region="广东")

    assert result["regions"] == ["广东"]
    assert len(result["metrics"]) == 1
    assert result["metrics"][0]["name"] == "urban_share"


def test_query_returns_units_sources_and_records(catalog) -> None:
    result = query_population_data(
        catalog,
        regions=["北京", "广东"],
        metrics=["birth_rate", "natural_growth_rate"],
        start_year=2021,
        end_year=2024,
        series_type="yearbook_snapshot",
    )

    assert result["count"] == 8
    assert result["total_count"] == 8
    assert result["units"] == {"birth_rate": "‰", "natural_growth_rate": "‰"}
    assert result["missing_years"] == []
    assert result["records"][0]["region"] in {"北京", "广东"}
    assert result["records"][0]["source_file"]


def test_query_reports_missing_2020(catalog) -> None:
    result = query_population_data(
        catalog,
        regions=["全国"],
        metrics=["natural_growth_rate"],
        start_year=2017,
        end_year=2024,
        series_type="yearbook_snapshot",
    )

    assert result["missing_years"] == [2020]


def test_query_limit_reports_truncation(catalog) -> None:
    result = query_population_data(
        catalog,
        regions=["全国", "北京", "广东"],
        metrics=["urban_share"],
        start_year=2015,
        end_year=2024,
        limit=5,
    )

    assert result["count"] == 5
    assert result["total_count"] > result["count"]
    assert result["truncated"] is True


@pytest.mark.parametrize(
    "kwargs, message",
    [
        ({"metric": "not_a_metric"}, "Unknown metrics"),
        ({"region": "不存在地区"}, "Unknown regions"),
    ],
)
def test_list_rejects_unknown_filters(catalog, kwargs, message) -> None:
    with pytest.raises(ToolInputError, match=message):
        list_population_datasets(catalog, **kwargs)


@pytest.mark.parametrize(
    "kwargs, message",
    [
        ({"regions": [], "metrics": ["urban_share"]}, "regions must contain"),
        ({"regions": ["北京"], "metrics": []}, "metrics must contain"),
        ({"regions": ["北京"], "metrics": ["bad"]}, "Unknown metrics"),
        (
            {
                "regions": ["北京"],
                "metrics": ["urban_share"],
                "start_year": 2025,
                "end_year": 2020,
            },
            "start_year",
        ),
        (
            {
                "regions": ["北京"],
                "metrics": ["urban_share"],
                "start_year": 2015,
                "end_year": 2020,
                "limit": 0,
            },
            "limit",
        ),
    ],
)
def test_query_rejects_invalid_parameters(catalog, kwargs, message) -> None:
    defaults = {"start_year": 2015, "end_year": 2024}
    defaults.update(kwargs)
    with pytest.raises(ToolInputError, match=message):
        query_population_data(catalog, **defaults)
