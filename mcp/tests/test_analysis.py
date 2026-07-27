"""Unit tests for the deterministic data layer (no network / no LLM needed)."""

from pathlib import Path

import pandas as pd

from hy3_data_analyst import analysis
from hy3_data_analyst.config import load_config
from hy3_data_analyst.data_store import DataStore

CSV = Path(__file__).resolve().parents[1] / "examples" / "sample_sales.csv"


def _df() -> pd.DataFrame:
    return pd.read_csv(CSV)


def _store() -> DataStore:
    return DataStore(load_config())


def test_load_dataset_registers_and_reads():
    store = _store()
    ds = store.load(str(CSV))
    assert len(ds.df) == 48
    assert "revenue" in ds.df.columns
    # dataset is retrievable by its id
    assert store.get(ds.dataset_id).dataset_id == ds.dataset_id


def test_schema_summary():
    summary = analysis.schema_summary(_df())
    assert summary["rows"] == 48
    assert summary["columns"] == 9
    assert len(summary["sample_rows"]) == 5


def test_profile_reports_stats_and_categories():
    profile = analysis.profile(_df())
    assert profile["rows"] == 48
    assert "revenue" in profile["numeric_stats"]
    assert "region" in profile["top_categories"]
    # 4 distinct regions in the sample data
    assert len(profile["top_categories"]["region"]) == 4
    # correlations present since there are multiple numeric columns
    assert "revenue" in profile["correlations"]


def test_aggregate_group_sum_matches_total():
    df = _df()
    result = analysis.aggregate(df, group_by=["region"], metric="revenue", agg="sum")
    assert result["agg"] == "sum"
    assert result["row_count"] == 4
    total = sum(r["revenue"] for r in result["records"])
    assert total == int(df["revenue"].sum())


def test_aggregate_count_with_filter():
    df = _df()
    result = analysis.aggregate(
        df,
        group_by=["product"],
        agg="count",
        filters=[{"column": "channel", "op": "==", "value": "Online"}],
    )
    assert result["metric"] is None
    online_rows = int((df["channel"] == "Online").sum())
    assert sum(r["count"] for r in result["records"]) == online_rows


def test_aggregate_rejects_unknown_agg():
    import pytest

    with pytest.raises(ValueError):
        analysis.aggregate(_df(), group_by=["region"], metric="revenue", agg="bogus")
