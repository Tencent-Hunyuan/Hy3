from __future__ import annotations

import json
import math
import statistics
from collections import defaultdict
from datetime import date, timedelta
from typing import Any, Literal

from hy3_data_analysis_mcp.datasets import Dataset, get_dataset, is_null, parse_date, parse_number


Aggregation = Literal["count", "distinct_count", "sum", "average"]
Frequency = Literal["day", "week", "month", "quarter", "year"]


def _round(value: float | None, digits: int = 4) -> float | None:
    return None if value is None or not math.isfinite(value) else round(value, digits)


def _parse_filters(filters_json: str) -> dict[str, Any]:
    if not filters_json.strip():
        return {}
    try:
        filters = json.loads(filters_json)
    except json.JSONDecodeError as exc:
        raise ValueError(f"filters_json is not valid JSON: {exc.msg}") from exc
    if not isinstance(filters, dict):
        raise ValueError("filters_json must be a JSON object")
    return filters


def _matches_filters(row: dict[str, Any], filters: dict[str, Any]) -> bool:
    for column, expected in filters.items():
        actual = row.get(column)
        if isinstance(expected, list):
            if str(actual) not in {str(value) for value in expected}:
                return False
        elif str(actual) != str(expected):
            return False
    return True


def _filter_rows(
    dataset: Dataset,
    filters_json: str,
    date_column: str,
    start_date: str,
    end_date: str,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    filters = _parse_filters(filters_json)
    unknown = [column for column in filters if column not in dataset.columns]
    if unknown:
        raise ValueError(f"unknown filter columns: {', '.join(unknown)}")

    start = parse_date(start_date) if start_date else None
    end = parse_date(end_date) if end_date else None
    if start_date and start is None:
        raise ValueError("start_date must be a recognizable date")
    if end_date and end is None:
        raise ValueError("end_date must be a recognizable date")
    if start and end and start > end:
        raise ValueError("start_date must not be after end_date")

    invalid_date_count = 0
    result = []
    for row in dataset.records:
        if not _matches_filters(row, filters):
            continue
        if date_column:
            parsed = parse_date(row.get(date_column))
            if parsed is None:
                invalid_date_count += 1
                continue
            if start and parsed < start:
                continue
            if end and parsed > end:
                continue
        result.append(row)
    return result, {
        "filters": filters,
        "start_date": start.isoformat() if start else None,
        "end_date": end.isoformat() if end else None,
        "invalid_date_rows_excluded": invalid_date_count,
    }


def _validate_columns(dataset: Dataset, columns: list[str]) -> None:
    missing = [column for column in columns if column and column not in dataset.columns]
    if missing:
        raise ValueError(f"unknown columns: {', '.join(missing)}")


def _aggregate(
    rows: list[dict[str, Any]],
    aggregation: Aggregation,
    entity_column: str,
    measure_column: str,
) -> tuple[float, dict[str, int]]:
    if aggregation == "count":
        return float(len(rows)), {"invalid_measure_rows": 0, "missing_entity_rows": 0}
    if aggregation == "distinct_count":
        values = [str(row.get(entity_column)) for row in rows if not is_null(row.get(entity_column))]
        return float(len(set(values))), {
            "invalid_measure_rows": 0,
            "missing_entity_rows": len(rows) - len(values),
        }

    values = [parse_number(row.get(measure_column)) for row in rows]
    numeric = [value for value in values if value is not None]
    invalid_count = len(values) - len(numeric)
    if aggregation == "sum":
        value = float(sum(numeric)) if numeric or not rows else math.nan
        return value, {"invalid_measure_rows": invalid_count, "missing_entity_rows": 0}
    if not numeric:
        return math.nan, {"invalid_measure_rows": invalid_count, "missing_entity_rows": 0}
    return float(statistics.fmean(numeric)), {
        "invalid_measure_rows": invalid_count,
        "missing_entity_rows": 0,
    }


def _period_start(value: date, frequency: Frequency) -> date:
    if frequency == "day":
        return value
    if frequency == "week":
        return value - timedelta(days=value.weekday())
    if frequency == "month":
        return date(value.year, value.month, 1)
    if frequency == "quarter":
        return date(value.year, ((value.month - 1) // 3) * 3 + 1, 1)
    return date(value.year, 1, 1)


def _next_period(value: date, frequency: Frequency) -> date:
    if frequency == "day":
        return value + timedelta(days=1)
    if frequency == "week":
        return value + timedelta(days=7)
    if frequency == "month":
        return date(value.year + (value.month == 12), value.month % 12 + 1, 1)
    if frequency == "quarter":
        month = value.month + 3
        return date(value.year + (month > 12), month - 12 if month > 12 else month, 1)
    return date(value.year + 1, 1, 1)


def _previous_period(value: date, frequency: Frequency) -> date:
    if frequency == "day":
        return value - timedelta(days=1)
    if frequency == "week":
        return value - timedelta(days=7)
    if frequency == "month":
        return date(value.year - (value.month == 1), 12 if value.month == 1 else value.month - 1, 1)
    if frequency == "quarter":
        month = value.month - 3
        return date(value.year - (month < 1), month + 12 if month < 1 else month, 1)
    return date(value.year - 1, 1, 1)


def _previous_year(value: date, frequency: Frequency) -> date:
    if frequency == "week":
        return value - timedelta(days=364)
    try:
        return value.replace(year=value.year - 1)
    except ValueError:
        return value.replace(year=value.year - 1, day=28)


def _period_label(value: date, frequency: Frequency) -> str:
    if frequency == "day":
        return value.isoformat()
    if frequency == "week":
        iso = value.isocalendar()
        return f"{iso.year}-W{iso.week:02d}"
    if frequency == "month":
        return value.strftime("%Y-%m")
    if frequency == "quarter":
        return f"{value.year}-Q{(value.month - 1) // 3 + 1}"
    return str(value.year)


def _change(current: float | None, comparison: float | None) -> dict[str, Any]:
    if current is None or comparison is None:
        return {"status": "not_comparable", "change_pct": None, "reason": "comparison period is missing"}
    if comparison == 0:
        return {
            "status": "not_comparable",
            "change_pct": None,
            "reason": "comparison period value is zero",
        }
    return {
        "status": "ok",
        "change_pct": _round((current - comparison) / abs(comparison) * 100),
        "reason": None,
    }


def _trend(values: list[float]) -> dict[str, Any]:
    if len(values) < 2:
        return {
            "status": "insufficient_data",
            "direction": None,
            "slope_per_period": None,
            "normalized_slope_pct": None,
        }
    x_mean = (len(values) - 1) / 2
    y_mean = statistics.fmean(values)
    denominator = sum((index - x_mean) ** 2 for index in range(len(values)))
    slope = sum((index - x_mean) * (value - y_mean) for index, value in enumerate(values)) / denominator
    tolerance = max(abs(y_mean) * 1e-6, 1e-12)
    direction = "up" if slope > tolerance else "down" if slope < -tolerance else "stable"
    normalized = slope / abs(y_mean) * 100 if abs(y_mean) > 1e-12 else None
    return {
        "status": "ok",
        "direction": direction,
        "slope_per_period": _round(slope),
        "normalized_slope_pct": _round(normalized),
    }


def _volatility(values: list[float]) -> dict[str, Any]:
    if len(values) < 2:
        return {
            "status": "insufficient_data",
            "series_mean": _round(values[0]) if values else None,
            "sample_stddev": None,
            "coefficient_of_variation_pct": None,
        }
    mean = statistics.fmean(values)
    sample_stddev = statistics.stdev(values)
    if abs(mean) <= 1e-12:
        return {
            "status": "not_comparable",
            "series_mean": _round(mean),
            "sample_stddev": _round(sample_stddev),
            "coefficient_of_variation_pct": None,
            "reason": "series mean is zero",
        }
    return {
        "status": "ok",
        "series_mean": _round(mean),
        "sample_stddev": _round(sample_stddev),
        "coefficient_of_variation_pct": _round(sample_stddev / abs(mean) * 100),
        "reason": None,
    }


def calculate_business_metrics(
    dataset_id: str,
    aggregation: Aggregation = "count",
    entity_column: str = "",
    measure_column: str = "",
    group_by: str = "",
    date_column: str = "",
    frequency: Frequency = "month",
    filters_json: str = "",
    start_date: str = "",
    end_date: str = "",
    fill_missing_periods: bool = True,
    top_n: int = 20,
) -> str:
    dataset = get_dataset(dataset_id)
    group_columns = [column.strip() for column in group_by.split(",") if column.strip()]
    _validate_columns(dataset, [entity_column, measure_column, date_column, *group_columns])
    if aggregation == "distinct_count" and not entity_column:
        raise ValueError("entity_column is required for distinct_count")
    if aggregation in {"sum", "average"} and not measure_column:
        raise ValueError("measure_column is required for sum or average")
    if start_date or end_date or fill_missing_periods:
        if not date_column:
            fill_missing_periods = False
            if start_date or end_date:
                raise ValueError("date_column is required when date bounds are provided")
    if top_n < 1 or top_n > 100:
        raise ValueError("top_n must be between 1 and 100")

    rows, filter_metadata = _filter_rows(dataset, filters_json, date_column, start_date, end_date)
    overall, quality = _aggregate(rows, aggregation, entity_column, measure_column)

    grouped_rows: dict[tuple[str, ...], list[dict[str, Any]]] = defaultdict(list)
    if group_columns:
        for row in rows:
            key = tuple(str(row.get(column, "")) for column in group_columns)
            grouped_rows[key].append(row)
    groups = []
    for key, items in grouped_rows.items():
        value, group_quality = _aggregate(items, aggregation, entity_column, measure_column)
        share = None
        if aggregation != "average" and overall and math.isfinite(overall):
            share = value / overall * 100
        groups.append(
            {
                "group": dict(zip(group_columns, key)),
                "value": _round(value),
                "share_pct": _round(share),
                "row_count": len(items),
                "data_quality": group_quality,
            }
        )
    groups.sort(
        key=lambda item: item["value"] if item["value"] is not None else -math.inf,
        reverse=True,
    )

    series: list[dict[str, Any]] = []
    trend = _trend([])
    volatility = _volatility([])
    latest_comparisons: dict[str, Any] = {}
    if date_column:
        period_rows: dict[date, list[dict[str, Any]]] = defaultdict(list)
        for row in rows:
            parsed = parse_date(row.get(date_column))
            if parsed is not None:
                period_rows[_period_start(parsed, frequency)].append(row)

        if period_rows:
            period = min(period_rows)
            final_period = max(period_rows)
            period_values: dict[date, float | None] = {}
            while period <= final_period:
                items = period_rows.get(period, [])
                if items:
                    value, _ = _aggregate(items, aggregation, entity_column, measure_column)
                    period_values[period] = value if math.isfinite(value) else None
                elif fill_missing_periods and aggregation != "average":
                    period_values[period] = 0.0
                elif fill_missing_periods:
                    period_values[period] = None
                period = _next_period(period, frequency)

            ordered_periods = sorted(period_values)
            for current_period in ordered_periods:
                current = period_values[current_period]
                previous = period_values.get(_previous_period(current_period, frequency))
                year_ago = period_values.get(_previous_year(current_period, frequency))
                series.append(
                    {
                        "period": _period_label(current_period, frequency),
                        "value": _round(current),
                        "period_over_period": _change(current, previous),
                        "year_over_year": _change(current, year_ago),
                    }
                )

            numeric_series = [
                value for value in (period_values[period] for period in ordered_periods) if value is not None
            ]
            trend = _trend(numeric_series)
            volatility = _volatility(numeric_series)
            latest_comparisons = {
                "latest_period": series[-1]["period"],
                "period_over_period": series[-1]["period_over_period"],
                "year_over_year": series[-1]["year_over_year"],
            }

    payload = {
        "dataset_id": dataset_id,
        "metric_definition": {
            "aggregation": aggregation,
            "entity_column": entity_column or None,
            "measure_column": measure_column or None,
            "group_by": group_columns,
            "date_column": date_column or None,
            "frequency": frequency if date_column else None,
            "share_note": (
                "Share is group value divided by overall value."
                if aggregation != "average"
                else "Share is not calculated for averages because it is not additive."
            ),
        },
        "scope": {
            "source_row_count": len(dataset.records),
            "analyzed_row_count": len(rows),
            **filter_metadata,
        },
        "quantity": {
            "value": _round(overall),
            "row_count": len(rows),
            "data_quality": quality,
        },
        "group_breakdown": groups[:top_n],
        "time_series": series,
        "latest_comparisons": latest_comparisons,
        "trend": trend,
        "volatility": volatility,
        "warnings": [
            warning
            for warning in (
                "No rows matched the requested scope." if not rows else "",
                "Average aggregation has no share metric." if aggregation == "average" else "",
                "No time metrics were calculated because date_column was omitted." if not date_column else "",
            )
            if warning
        ],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def analyze_segment_associations(
    dataset_id: str,
    dimension_a: str,
    dimension_b: str,
    entity_column: str = "",
    weight_column: str = "",
    filters_json: str = "",
    min_cell_count: int = 3,
    min_cell_share_pct: float = 0.0,
    tgi_threshold: float = 150.0,
    top_n: int = 20,
) -> str:
    dataset = get_dataset(dataset_id)
    _validate_columns(dataset, [dimension_a, dimension_b, entity_column, weight_column])
    if dimension_a == dimension_b:
        raise ValueError("dimension_a and dimension_b must be different")
    if entity_column and weight_column:
        raise ValueError("entity_column and weight_column cannot be used together")
    if min_cell_count < 1:
        raise ValueError("min_cell_count must be at least 1")
    if min_cell_share_pct < 0 or min_cell_share_pct > 100:
        raise ValueError("min_cell_share_pct must be between 0 and 100")
    if tgi_threshold < 0:
        raise ValueError("tgi_threshold must not be negative")
    if top_n < 1 or top_n > 100:
        raise ValueError("top_n must be between 1 and 100")

    rows, filter_metadata = _filter_rows(dataset, filters_json, "", "", "")
    usable = []
    for row in rows:
        if (
            is_null(row.get(dimension_a))
            or is_null(row.get(dimension_b))
            or (entity_column and is_null(row.get(entity_column)))
        ):
            continue
        if weight_column:
            weight = parse_number(row.get(weight_column))
            if weight is None or weight < 0:
                continue
        usable.append(row)
    if entity_column:
        seen: set[tuple[str, str, str]] = set()
        distinct_rows = []
        for row in usable:
            key = (
                str(row.get(entity_column)),
                str(row.get(dimension_a)),
                str(row.get(dimension_b)),
            )
            if key not in seen:
                seen.add(key)
                distinct_rows.append(row)
        usable = distinct_rows

    total = sum(parse_number(row.get(weight_column)) or 0.0 for row in usable) if weight_column else float(len(usable))
    a_counts: dict[str, float] = defaultdict(float)
    b_counts: dict[str, float] = defaultdict(float)
    cells: dict[tuple[str, str], float] = defaultdict(float)
    source_cell_rows: dict[tuple[str, str], int] = defaultdict(int)
    for row in usable:
        a = str(row.get(dimension_a))
        b = str(row.get(dimension_b))
        weight = parse_number(row.get(weight_column)) if weight_column else 1.0
        value = weight or 0.0
        a_counts[a] += value
        b_counts[b] += value
        cells[(a, b)] += value
        source_cell_rows[(a, b)] += 1

    associations = []
    if total:
        for (a, b), cell_value in cells.items():
            cell_share = cell_value / total * 100
            if cell_value < min_cell_count or cell_share < min_cell_share_pct:
                continue
            conditional = cell_value / a_counts[a]
            baseline = b_counts[b] / total
            tgi = conditional / baseline * 100 if baseline else None
            associations.append(
                {
                    dimension_a: a,
                    dimension_b: b,
                    "cell_count": _round(cell_value),
                    "source_row_count": source_cell_rows[(a, b)],
                    "cell_share_pct": _round(cell_share),
                    "segment_total": _round(a_counts[a]),
                    "baseline_total": _round(b_counts[b]),
                    "conditional_share_pct": _round(conditional * 100),
                    "baseline_share_pct": _round(baseline * 100),
                    "tgi": _round(tgi),
                    "above_threshold": tgi is not None and tgi >= tgi_threshold,
                }
            )
    associations.sort(key=lambda item: (item["tgi"] or -math.inf, item["cell_count"]), reverse=True)
    by_coverage = sorted(
        associations,
        key=lambda item: (item["cell_share_pct"], item["tgi"] or -math.inf),
        reverse=True,
    )

    excluded = len(rows) - len(usable)
    payload = {
        "dataset_id": dataset_id,
        "definition": {
            "formula": "TGI = P(dimension_b | dimension_a) / P(dimension_b) * 100",
            "dimension_a": dimension_a,
            "dimension_b": dimension_b,
            "conditioning_direction": f"P({dimension_b} | {dimension_a})",
            "baseline_universe": "all usable weighted values after filters" if weight_column else "all usable rows after filters",
            "counting_unit": (
                f"sum of {weight_column}"
                if weight_column
                else f"distinct {entity_column}-dimension pairs"
                if entity_column
                else "rows"
            ),
            "interpretation": (
                "100 means no over-indexing; above 100 means the pair is more common inside the segment. "
                "TGI indicates association, not causality or business scale."
            ),
        },
        "scope": {
            "source_row_count": len(dataset.records),
            "filtered_row_count": len(rows),
            "usable_row_count": len(usable),
            "usable_count": _round(total),
            "excluded_missing_or_duplicate_count": excluded,
            **filter_metadata,
        },
        "high_tgi_associations": associations[:top_n],
        "high_coverage_associations": by_coverage[:top_n],
        "thresholds": {
            "min_cell_count": min_cell_count,
            "min_cell_share_pct": min_cell_share_pct,
            "tgi_threshold": tgi_threshold,
        },
        "warnings": ["No usable rows remain after filters and missing-value exclusions."] if not total else [],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)
