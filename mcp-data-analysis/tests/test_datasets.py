from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hy3_data_analysis_mcp.datasets import clear_registry, get_dataset, inspect_dataset, parse_number


class DatasetTests(unittest.TestCase):
    def setUp(self) -> None:
        clear_registry()

    def test_inspects_csv_without_exposing_samples_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sales.csv"
            path.write_text("id,date,region,revenue\n1,2026-01-01,East,100\n2,,West,200\n")
            with patch.dict(os.environ, {"DATA_ANALYSIS_ALLOWED_ROOTS": directory}):
                result = json.loads(inspect_dataset(str(path)))

            self.assertEqual(result["row_count"], 2)
            self.assertEqual(result["suggested_columns"]["dates"], ["date"])
            self.assertIn("revenue", result["suggested_columns"]["measures"])
            self.assertNotIn("sample_values", result["columns"][0])
            self.assertEqual(len(get_dataset(result["dataset_id"]).records), 2)

    def test_inspects_json_records_envelope(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data.json"
            path.write_text(json.dumps({"records": [{"id": 1}, {"id": 2}]}))
            with patch.dict(os.environ, {"DATA_ANALYSIS_ALLOWED_ROOTS": directory}):
                result = json.loads(inspect_dataset(str(path), include_sample_values=True))

            self.assertEqual(result["row_count"], 2)
            self.assertEqual(result["columns"][0]["sample_values"], [1, 2])

    def test_rejects_path_outside_allowlist(self) -> None:
        with tempfile.TemporaryDirectory() as allowed, tempfile.TemporaryDirectory() as outside:
            path = Path(outside) / "data.csv"
            path.write_text("id\n1\n")
            with patch.dict(os.environ, {"DATA_ANALYSIS_ALLOWED_ROOTS": allowed}):
                with self.assertRaisesRegex(ValueError, "outside DATA_ANALYSIS_ALLOWED_ROOTS"):
                    inspect_dataset(str(path))

    def test_rejects_non_record_json(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data.json"
            path.write_text('{"value": 1}')
            with patch.dict(os.environ, {"DATA_ANALYSIS_ALLOWED_ROOTS": directory}):
                with self.assertRaisesRegex(ValueError, "records array"):
                    inspect_dataset(str(path))

    def test_rejects_non_finite_numbers(self) -> None:
        self.assertIsNone(parse_number("Infinity"))
        self.assertIsNone(parse_number("-inf"))


if __name__ == "__main__":
    unittest.main()
