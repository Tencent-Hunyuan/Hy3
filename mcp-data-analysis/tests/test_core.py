from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hy3_data_analysis_mcp.core import (
    describe_charts_with_hy3,
    generate_business_report,
    interpret_metrics_with_hy3,
)
from hy3_data_analysis_mcp.datasets import clear_registry


class Hy3CoreTests(unittest.TestCase):
    def test_interpretation_dry_run_contains_guardrails(self) -> None:
        with patch.dict(os.environ, {"HY3_DRY_RUN": "1"}):
            result = interpret_metrics_with_hy3('{"quantity":{"value":42}}')
        self.assertIn("[dry-run]", result)
        self.assertIn("do not recalculate, alter, or invent any number", result)
        self.assertIn("never reverse this direction", result)
        self.assertIn('"facts"', result)

    def test_chart_dry_run_contains_chart_schema(self) -> None:
        with patch.dict(os.environ, {"HY3_DRY_RUN": "1"}):
            result = describe_charts_with_hy3('{"time_series":[]}', max_charts=2)
        self.assertIn('"charts"', result)
        self.assertIn("accessibility_description", result)

    def test_generate_report_runs_end_to_end_in_dry_run(self) -> None:
        clear_registry()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sales.csv"
            path.write_text(
                "id,date,region,product,revenue\n"
                "1,2025-01-01,East,A,100\n"
                "2,2025-02-01,West,B,200\n"
                "3,2026-01-01,East,A,150\n"
                "4,2026-02-01,West,B,250\n"
            )
            with patch.dict(
                os.environ,
                {"HY3_DRY_RUN": "1", "DATA_ANALYSIS_ALLOWED_ROOTS": directory},
            ):
                result = json.loads(
                    generate_business_report(
                        str(path),
                        aggregation="sum",
                        measure_column="revenue",
                        group_by="region",
                        date_column="date",
                        dimension_a="region",
                        dimension_b="product",
                    )
                )
        self.assertEqual(result["metrics"]["quantity"]["value"], 700.0)
        self.assertIsNotNone(result["tgi"])
        self.assertIn("[dry-run]", result["report"])


if __name__ == "__main__":
    unittest.main()
