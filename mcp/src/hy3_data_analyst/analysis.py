"""Deterministic, pandas-based analysis helpers.

These functions never call the LLM. They compute the grounded statistics that
the Hy3-powered tools reason over, and they back the standalone ``profile`` /
``query`` tools. All outputs are plain JSON-serialisable Python objects.
"""

from __future__ import annotations

import json
from typing import Any

import numpy as np
import pandas as pd

_ALLOWED_AGG = {
    "sum",
    "mean",
    "median",
    "min",
    "max",
    "count",
    "std",
    "var",
    "nunique",
}


def _records(df: pd.DataFrame) -> list[dict]:
    return json.loads(df.to_json(orient="records", date_format="iso"))


def _to_native(value: Any) -> Any:
    """Convert a scalar to a JSON-friendly Python value (NaN -> None)."""

    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass  # non-scalar (e.g. list) — leave as-is
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.floating):
        return float(value)
    return value


def schema_summary(df: pd.DataFrame, sample_rows: int = 5) -> dict:
    """Lightweight shape + dtypes + a few sample rows."""

    return {
        "rows": int(len(df)),
        "columns": int(df.shape[1]),
        "column_types": {c: str(df[c].dtype) for c in df.columns},
        "sample_rows": _records(df.head(sample_rows)),
    }


def profile(df: pd.DataFrame) -> dict:
    """Full descriptive profile: per-column stats, numeric describe, top
    categories, and a numeric correlation matrix."""

    n = len(df)
    column_summary = []
    for col in df.columns:
        series = df[col]
        column_summary.append(
            {
                "name": col,
                "dtype": str(series.dtype),
                "non_null": int(series.notna().sum()),
                "nulls": int(series.isna().sum()),
                "null_pct": round(float(series.isna().mean() * 100), 2) if n else 0.0,
                "unique": int(series.nunique(dropna=True)),
            }
        )

    numeric = df.select_dtypes(include="number")
    numeric_stats: dict = {}
    if not numeric.empty:
        numeric_stats = json.loads(numeric.describe().round(4).to_json())

    top_categories: dict = {}
    for col in df.select_dtypes(include=["object", "category", "bool"]).columns:
        counts = df[col].value_counts(dropna=True).head(5)
        top_categories[col] = {str(k): int(v) for k, v in counts.items()}

    correlations: dict = {}
    if numeric.shape[1] >= 2:
        correlations = json.loads(numeric.corr(numeric_only=True).round(3).to_json())

    return {
        "rows": int(n),
        "columns": int(df.shape[1]),
        "column_summary": column_summary,
        "numeric_stats": numeric_stats,
        "top_categories": top_categories,
        "correlations": correlations,
    }


def compact_summary(
    df: pd.DataFrame,
    focus_columns: list[str] | None = None,
    sample_rows: int = 5,
) -> dict:
    """A token-efficient profile suitable for feeding to the LLM.

    Reuses ``profile`` (already capped to top-5 categories) and appends a few
    sample rows. The whole dataset is never sent.
    """

    summary = profile(df)
    summary["sample_rows"] = _records(df.head(sample_rows))
    if focus_columns:
        summary["focus_columns"] = [c for c in focus_columns if c in df.columns]
    return summary


def _apply_filter(df: pd.DataFrame, flt: dict) -> pd.DataFrame:
    column = flt.get("column")
    op = str(flt.get("op", "==")).lower()
    value = flt.get("value")
    if column not in df.columns:
        raise ValueError(f"Filter column '{column}' not found in dataset.")
    series = df[column]
    if op in ("==", "eq"):
        return df[series == value]
    if op in ("!=", "ne"):
        return df[series != value]
    if op in (">", "gt"):
        return df[series > value]
    if op in (">=", "ge"):
        return df[series >= value]
    if op in ("<", "lt"):
        return df[series < value]
    if op in ("<=", "le"):
        return df[series <= value]
    if op == "in":
        return df[series.isin(value if isinstance(value, list) else [value])]
    if op in ("not_in", "notin"):
        return df[~series.isin(value if isinstance(value, list) else [value])]
    if op == "contains":
        return df[series.astype(str).str.contains(str(value), case=False, na=False)]
    raise ValueError(
        f"Unsupported filter op '{op}'. Use ==, !=, >, >=, <, <=, in, not_in, contains."
    )


def aggregate(
    df: pd.DataFrame,
    group_by: list[str] | None = None,
    metric: str | None = None,
    agg: str = "sum",
    filters: list[dict] | None = None,
    limit: int = 50,
) -> dict:
    """Safe groupby / aggregate / filter without executing arbitrary code."""

    group_by = group_by or []
    agg = (agg or "sum").lower()
    if agg not in _ALLOWED_AGG:
        raise ValueError(
            f"Unsupported agg '{agg}'. Allowed: {', '.join(sorted(_ALLOWED_AGG))}."
        )

    for col in group_by:
        if col not in df.columns:
            raise ValueError(f"group_by column '{col}' not found in dataset.")
    if metric is not None and metric not in df.columns:
        raise ValueError(f"metric column '{metric}' not found in dataset.")

    work = df
    applied_filters = []
    for flt in filters or []:
        work = _apply_filter(work, flt)
        applied_filters.append(flt)

    count_mode = metric is None or agg == "count"

    if group_by:
        grouped = work.groupby(group_by, dropna=False)
        if count_mode:
            result = grouped.size().reset_index(name="count")
            sort_col = "count"
        else:
            result = grouped[metric].agg(agg).reset_index()
            sort_col = metric
        result = result.sort_values(sort_col, ascending=False).head(limit)
        records = _records(result)
        columns = list(result.columns)
    else:
        if count_mode:
            records = [{"count": int(len(work))}]
            columns = ["count"]
        else:
            value = getattr(work[metric], agg)()
            key = f"{agg}_{metric}"
            records = [{key: _to_native(value)}]
            columns = [key]

    return {
        "group_by": group_by,
        "metric": metric,
        "agg": agg,
        "filters": applied_filters,
        "row_count": len(records),
        "columns": columns,
        "records": records,
    }
