from __future__ import annotations

import json
import os
import sys

from hy3_data_analysis_mcp.core import interpret_metrics_with_hy3


def main() -> None:
    if not os.environ.get("HY3_API_KEY"):
        raise RuntimeError("HY3_API_KEY is required for this live test")
    if os.environ.get("HY3_DRY_RUN", "").lower() in {"1", "true", "yes", "on"}:
        raise RuntimeError("HY3_DRY_RUN must be disabled for this live test")

    metrics = {
        "quantity": {"value": 1200, "unit": "orders"},
        "latest_comparisons": {
            "latest_period": "2026-06",
            "period_over_period": {"status": "ok", "change_pct": 8.5},
            "year_over_year": {"status": "ok", "change_pct": 21.0},
        },
        "trend": {"status": "ok", "direction": "up", "slope_per_period": 12.4},
        "volatility": {"status": "ok", "coefficient_of_variation_pct": 9.8},
    }
    response = interpret_metrics_with_hy3(
        json.dumps(metrics),
        business_context="Synthetic monthly order data used only for a connectivity test.",
        analysis_goal="Summarize the observed performance without inventing numbers.",
        reasoning="low",
    )
    if "[dry-run]" in response:
        raise RuntimeError("Hy3 was not called")
    if not response.strip():
        raise RuntimeError("Hy3 returned an empty response")
    print(response)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"Hy3 live test failed: {exc}", file=sys.stderr)
        raise
