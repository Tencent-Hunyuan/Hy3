from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hy3_data_analysis_mcp.datasets import clear_registry, inspect_dataset
from hy3_data_analysis_mcp.metrics import analyze_segment_associations, calculate_business_metrics


class MetricTests(unittest.TestCase):
    def setUp(self) -> None:
        clear_registry()
        self.directory = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"DATA_ANALYSIS_ALLOWED_ROOTS": self.directory.name})
        self.env.start()

    def tearDown(self) -> None:
        self.env.stop()
        self.directory.cleanup()

    def _load(self, records: list[dict[str, object]]) -> str:
        path = Path(self.directory.name) / "data.json"
        path.write_text(json.dumps(records))
        return json.loads(inspect_dataset(str(path)))["dataset_id"]

    def test_quantity_share_mom_yoy_trend_and_volatility(self) -> None:
        dataset_id = self._load(
            [
                {"id": "1", "date": "2025-01-05", "region": "East", "revenue": 100},
                {"id": "2", "date": "2025-01-20", "region": "West", "revenue": 300},
                {"id": "3", "date": "2025-02-05", "region": "East", "revenue": 150},
                {"id": "4", "date": "2026-01-05", "region": "East", "revenue": 200},
                {"id": "5", "date": "2026-01-20", "region": "West", "revenue": 400},
                {"id": "6", "date": "2026-02-05", "region": "East", "revenue": 300},
            ]
        )
        result = json.loads(
            calculate_business_metrics(
                dataset_id,
                aggregation="sum",
                measure_column="revenue",
                group_by="region",
                date_column="date",
                frequency="month",
            )
        )

        self.assertEqual(result["quantity"]["value"], 1450.0)
        self.assertEqual(result["group_breakdown"][0]["group"], {"region": "East"})
        self.assertAlmostEqual(result["group_breakdown"][0]["share_pct"], 51.7241)
        self.assertEqual(len(result["time_series"]), 14)
        self.assertEqual(result["time_series"][2]["value"], 0.0)
        self.assertEqual(result["latest_comparisons"]["period_over_period"]["change_pct"], -50.0)
        self.assertEqual(result["latest_comparisons"]["year_over_year"]["change_pct"], 100.0)
        self.assertIn(result["trend"]["direction"], {"up", "down", "stable"})
        self.assertGreater(result["volatility"]["series_mean"], 0)
        self.assertGreater(result["volatility"]["sample_stddev"], 0)
        self.assertGreater(result["volatility"]["coefficient_of_variation_pct"], 0)

    def test_missing_previous_period_is_not_compared_when_not_filled(self) -> None:
        dataset_id = self._load(
            [
                {"date": "2025-01-01", "value": 10},
                {"date": "2025-03-01", "value": 20},
            ]
        )
        result = json.loads(
            calculate_business_metrics(
                dataset_id,
                aggregation="sum",
                measure_column="value",
                date_column="date",
                fill_missing_periods=False,
            )
        )
        self.assertEqual(result["time_series"][-1]["period_over_period"]["status"], "not_comparable")

    def test_average_does_not_report_share_or_zero_fill(self) -> None:
        dataset_id = self._load(
            [
                {"date": "2026-01-01", "region": "East", "score": 10},
                {"date": "2026-03-01", "region": "West", "score": 20},
            ]
        )
        result = json.loads(
            calculate_business_metrics(
                dataset_id,
                aggregation="average",
                measure_column="score",
                group_by="region",
                date_column="date",
            )
        )
        self.assertIsNone(result["group_breakdown"][0]["share_pct"])
        self.assertIsNone(result["time_series"][1]["value"])

    def test_distinct_count_requires_entity(self) -> None:
        dataset_id = self._load([{"id": "1"}])
        with self.assertRaisesRegex(ValueError, "entity_column"):
            calculate_business_metrics(dataset_id, aggregation="distinct_count")

    def test_invalid_numeric_column_is_not_reported_as_zero(self) -> None:
        dataset_id = self._load([{"amount": "unknown"}, {"amount": "n/a"}])
        result = json.loads(
            calculate_business_metrics(dataset_id, aggregation="sum", measure_column="amount")
        )
        self.assertIsNone(result["quantity"]["value"])
        self.assertEqual(result["quantity"]["data_quality"]["invalid_measure_rows"], 2)

    def test_tgi_uses_explicit_baseline_and_sample_sizes(self) -> None:
        dataset_id = self._load(
            [
                {"id": "1", "region": "East", "product": "A"},
                {"id": "2", "region": "East", "product": "A"},
                {"id": "3", "region": "East", "product": "A"},
                {"id": "4", "region": "East", "product": "B"},
                {"id": "5", "region": "West", "product": "A"},
                {"id": "6", "region": "West", "product": "B"},
                {"id": "7", "region": "West", "product": "B"},
                {"id": "8", "region": "West", "product": "B"},
            ]
        )
        result = json.loads(
            analyze_segment_associations(
                dataset_id,
                "region",
                "product",
                min_cell_count=1,
                tgi_threshold=150,
            )
        )
        east_a = next(
            item
            for item in result["high_tgi_associations"]
            if item["region"] == "East" and item["product"] == "A"
        )
        self.assertEqual(east_a["cell_count"], 3)
        self.assertEqual(east_a["conditional_share_pct"], 75.0)
        self.assertEqual(east_a["baseline_share_pct"], 50.0)
        self.assertEqual(east_a["tgi"], 150.0)
        self.assertTrue(east_a["above_threshold"])

    def test_tgi_supports_aggregated_weight_column(self) -> None:
        dataset_id = self._load(
            [
                {"region": "East", "product": "A", "tickets": 30},
                {"region": "East", "product": "B", "tickets": 10},
                {"region": "West", "product": "A", "tickets": 10},
                {"region": "West", "product": "B", "tickets": 30},
            ]
        )
        result = json.loads(
            analyze_segment_associations(
                dataset_id,
                "region",
                "product",
                weight_column="tickets",
                min_cell_count=1,
            )
        )
        east_a = next(
            item
            for item in result["high_tgi_associations"]
            if item["region"] == "East" and item["product"] == "A"
        )
        self.assertEqual(result["definition"]["counting_unit"], "sum of tickets")
        self.assertEqual(result["definition"]["conditioning_direction"], "P(product | region)")
        self.assertEqual(result["scope"]["usable_count"], 80.0)
        self.assertEqual(east_a["cell_count"], 30.0)
        self.assertEqual(east_a["source_row_count"], 1)
        self.assertEqual(east_a["tgi"], 150.0)

    def test_tgi_rejects_entity_and_weight_together(self) -> None:
        dataset_id = self._load([{"id": "1", "region": "East", "product": "A", "tickets": 1}])
        with self.assertRaisesRegex(ValueError, "cannot be used together"):
            analyze_segment_associations(
                dataset_id,
                "region",
                "product",
                entity_column="id",
                weight_column="tickets",
            )


if __name__ == "__main__":
    unittest.main()
