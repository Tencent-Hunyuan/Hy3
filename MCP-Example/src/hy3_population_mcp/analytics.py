"""Deterministic statistics used as the trusted context for Hy3."""

from __future__ import annotations

from typing import Any

from .data_loader import METRICS, PopulationDataCatalog
from .exceptions import ToolInputError
from .tools.local import query_population_data


def _effective_series_type(metrics: list[str], series_type: str | None) -> str:
    if series_type is not None:
        return series_type
    if metrics == ["urban_share"]:
        return "urbanization_revised_series"
    return "yearbook_snapshot"


def compare_population_regions(
    catalog: PopulationDataCatalog,
    regions: list[str],
    metrics: list[str],
    year: int,
    series_type: str | None = None,
) -> dict[str, Any]:
    """Calculate rankings and differences for one year without model-generated numbers."""

    selected_series = _effective_series_type(metrics, series_type)
    result = query_population_data(
        catalog,
        regions=regions,
        metrics=metrics,
        start_year=year,
        end_year=year,
        series_type=selected_series,
        limit=1000,
    )
    records = result["records"]
    facts: dict[str, Any] = {
        "year": year,
        "series_type": selected_series,
        "records": records,
        "rankings": {},
        "differences": {},
    }
    for metric in metrics:
        column = METRICS[metric][0]
        values = {
            record["region"]: record[column] for record in records if record.get(column) is not None
        }
        if not values:
            continue
        ranking = sorted(values.items(), key=lambda item: item[1], reverse=True)
        highest_region, highest_value = ranking[0]
        lowest_region, lowest_value = ranking[-1]
        facts["rankings"][metric] = [
            {"region": region, "value": value, "rank": index}
            for index, (region, value) in enumerate(ranking, start=1)
        ]
        facts["differences"][metric] = {
            "highest": {"region": highest_region, "value": highest_value},
            "lowest": {"region": lowest_region, "value": lowest_value},
            "absolute_difference": highest_value - lowest_value,
            "unit": METRICS[metric][1],
        }

    if not facts["rankings"]:
        raise ToolInputError(f"No usable data found for year {year}.")
    return {
        "facts": facts,
        "missing_years": result["missing_years"],
        "units": result["units"],
        "sources": result["sources"],
        "data_notes": result["data_notes"],
    }


def analyze_population_trend(
    catalog: PopulationDataCatalog,
    region: str,
    metrics: list[str],
    start_year: int,
    end_year: int,
    series_type: str | None = None,
    chart_type: str = "auto",
) -> dict[str, Any]:
    """Calculate trend statistics and a chart specification for one region."""

    selected_series = _effective_series_type(metrics, series_type)
    result = query_population_data(
        catalog,
        regions=[region],
        metrics=metrics,
        start_year=start_year,
        end_year=end_year,
        series_type=selected_series,
        limit=1000,
    )
    records = result["records"]
    trends: dict[str, Any] = {}
    chart_series: list[dict[str, Any]] = []

    for metric in metrics:
        column = METRICS[metric][0]
        values_by_year = {
            int(record["year"]): record[column]
            for record in records
            if record.get(column) is not None
        }
        if not values_by_year:
            continue
        ordered = sorted(values_by_year.items())
        first_year, first_value = ordered[0]
        last_year, last_value = ordered[-1]
        absolute_change = last_value - first_value
        relative_change = absolute_change / abs(first_value) * 100 if first_value != 0 else None
        yearly_changes = [
            {
                "from_year": previous_year,
                "to_year": current_year,
                "change": current_value - previous_value,
            }
            for (previous_year, previous_value), (current_year, current_value) in zip(
                ordered, ordered[1:], strict=False
            )
        ]
        largest_change = (
            max(yearly_changes, key=lambda item: abs(item["change"])) if yearly_changes else None
        )
        trends[metric] = {
            "unit": METRICS[metric][1],
            "available_years": [year_value for year_value, _ in ordered],
            "start": {"year": first_year, "value": first_value},
            "end": {"year": last_year, "value": last_value},
            "absolute_change": absolute_change,
            "relative_change_pct": relative_change,
            "yearly_changes": yearly_changes,
            "largest_absolute_yearly_change": largest_change,
        }
        chart_series.append(
            {
                "name": metric,
                "unit": METRICS[metric][1],
                "data": [{"year": year_value, "value": value} for year_value, value in ordered],
            }
        )

    if not trends:
        raise ToolInputError(f"No usable data found for {region} in the requested range.")
    selected_chart_type = "line" if chart_type == "auto" else chart_type
    if selected_chart_type not in {"line", "bar"}:
        raise ToolInputError("chart_type must be one of: auto, line, bar.")
    return {
        "facts": {
            "region": region,
            "start_year": start_year,
            "end_year": end_year,
            "series_type": selected_series,
            "trends": trends,
        },
        "chart": {
            "type": selected_chart_type,
            "title": f"{region} population indicators ({start_year}-{end_year})",
            "x_axis": {"field": "year", "label": "Year"},
            "series": chart_series,
        },
        "missing_years": result["missing_years"],
        "sources": result["sources"],
        "data_notes": result["data_notes"],
    }
