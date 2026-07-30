"""Local, deterministic MCP tool operations over the population catalog."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

import pandas as pd

from ..data_loader import METRICS, PopulationDataCatalog
from ..exceptions import ToolInputError

MAX_QUERY_ROWS = 200


def _validate_metric_names(metrics: Iterable[str]) -> list[str]:
    selected = list(metrics)
    if not selected:
        raise ToolInputError("metrics must contain at least one metric name.")
    unknown = sorted(set(selected) - set(METRICS))
    if unknown:
        raise ToolInputError(
            f"Unknown metrics: {', '.join(unknown)}. Available metrics: {', '.join(METRICS)}."
        )
    return list(dict.fromkeys(selected))


def _validate_regions(catalog: PopulationDataCatalog, regions: Iterable[str]) -> list[str]:
    selected = list(regions)
    if not selected:
        raise ToolInputError("regions must contain at least one region.")
    known = set(catalog.catalog_info().regions)
    unknown = sorted(set(selected) - known)
    if unknown:
        raise ToolInputError(f"Unknown regions: {', '.join(unknown)}.")
    return list(dict.fromkeys(selected))


def _validate_year_range(start_year: int, end_year: int) -> None:
    if start_year > end_year:
        raise ToolInputError("start_year must be less than or equal to end_year.")
    if start_year < 1900 or end_year > 2100:
        raise ToolInputError("Year values must be between 1900 and 2100.")


def _json_safe(value: Any) -> Any:
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        return value.item()
    return value


def _records(frame: pd.DataFrame, columns: list[str]) -> list[dict[str, Any]]:
    return [
        {column: _json_safe(value) for column, value in row.items()}
        for row in frame[columns].to_dict(orient="records")
    ]


def list_population_datasets(
    catalog: PopulationDataCatalog,
    metric: str | None = None,
    region: str | None = None,
) -> dict[str, Any]:
    """Return discoverable dataset metadata without requiring a Hy3 API key."""

    if metric is not None:
        _validate_metric_names([metric])
    if region is not None:
        _validate_regions(catalog, [region])

    info = catalog.catalog_info()
    selected_metrics = [item for item in info.metrics if metric is None or item.name == metric]
    selected_regions = [region] if region is not None else info.regions
    return {
        "regions": selected_regions,
        "metrics": [item.model_dump(mode="json") for item in selected_metrics],
        "source_files": info.source_files,
        "data_notes": info.data_notes,
        "selected_metric": metric,
        "selected_region": region,
    }


def query_population_data(
    catalog: PopulationDataCatalog,
    regions: list[str],
    metrics: list[str],
    start_year: int,
    end_year: int,
    series_type: str | None = None,
    limit: int = MAX_QUERY_ROWS,
) -> dict[str, Any]:
    """Filter canonical population observations and return provenance metadata."""

    selected_regions = _validate_regions(catalog, regions)
    selected_metrics = _validate_metric_names(metrics)
    _validate_year_range(start_year, end_year)
    if series_type is not None and series_type not in {
        "urbanization_revised_series",
        "yearbook_snapshot",
    }:
        raise ToolInputError(f"Unknown series_type: {series_type}.")
    if limit < 1 or limit > 1000:
        raise ToolInputError("limit must be between 1 and 1000.")

    frame = catalog.frame
    frame = frame[
        frame["region"].isin(selected_regions) & frame["year"].between(start_year, end_year)
    ]
    if series_type is not None:
        frame = frame[frame["series_type"] == series_type]

    metric_columns = [METRICS[metric][0] for metric in selected_metrics]
    presence = frame[metric_columns].notna().any(axis=1)
    frame = frame[presence].sort_values(["year", "region", "series_type"], kind="stable")
    total_count = len(frame)
    requested_years = set(range(start_year, end_year + 1))
    available_years = set(frame["year"].dropna().astype(int))
    missing_years = sorted(requested_years - available_years)
    truncated = total_count > limit
    frame = frame.head(limit)

    output_columns = [
        "year",
        "region",
        *metric_columns,
        "source_file",
        "source_table",
        "source_image",
        "yearbook_year",
        "series_type",
    ]
    return {
        "records": _records(frame, output_columns),
        "count": len(frame),
        "total_count": total_count,
        "truncated": truncated,
        "limit": limit,
        "units": {metric: METRICS[metric][1] for metric in selected_metrics},
        "sources": sorted(frame["source_file"].unique().tolist()),
        "missing_years": missing_years,
        "data_notes": catalog.catalog_info().data_notes,
        "query": {
            "regions": selected_regions,
            "metrics": selected_metrics,
            "start_year": start_year,
            "end_year": end_year,
            "series_type": series_type,
        },
    }
