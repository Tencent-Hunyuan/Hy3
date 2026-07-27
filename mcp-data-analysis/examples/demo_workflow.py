from __future__ import annotations

import json
import os
from pathlib import Path

from hy3_data_analysis_mcp.core import describe_charts_with_hy3, interpret_metrics_with_hy3
from hy3_data_analysis_mcp.datasets import inspect_dataset
from hy3_data_analysis_mcp.metrics import analyze_segment_associations, calculate_business_metrics


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    sample = root / "examples" / "sample_sales.csv"
    os.environ.setdefault("DATA_ANALYSIS_ALLOWED_ROOTS", str(root / "examples"))
    os.environ.setdefault("HY3_DRY_RUN", "1")

    profile = json.loads(inspect_dataset(str(sample)))
    metrics = calculate_business_metrics(
        dataset_id=profile["dataset_id"],
        aggregation="sum",
        measure_column="revenue",
        group_by="region,channel",
        date_column="order_date",
        frequency="month",
    )
    tgi = analyze_segment_associations(
        dataset_id=profile["dataset_id"],
        dimension_a="region",
        dimension_b="product",
        entity_column="order_id",
        min_cell_count=2,
    )
    combined = json.dumps(
        {"business_metrics": json.loads(metrics), "segment_associations": json.loads(tgi)},
        ensure_ascii=False,
    )

    print("=== 1. Dataset profile ===")
    print(json.dumps(profile, ensure_ascii=False, indent=2))
    print("\n=== 2. Deterministic metrics ===")
    print(metrics)
    print("\n=== 3. TGI associations ===")
    print(tgi)
    print("\n=== 4. Hy3 interpretation ===")
    print(
        interpret_metrics_with_hy3(
            combined,
            business_context="Synthetic B2B sales data",
            analysis_goal="Explain revenue growth and segment opportunities",
        )
    )
    print("\n=== 5. Hy3 chart descriptions ===")
    print(describe_charts_with_hy3(combined, analysis_goal="Present the main changes and mix"))


if __name__ == "__main__":
    main()
