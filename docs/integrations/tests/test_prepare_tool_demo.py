from __future__ import annotations

import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "prepare_tool_demo.py"
SPEC = importlib.util.spec_from_file_location("prepare_tool_demo", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ToolDemoTests(unittest.TestCase):
    def test_prepared_fixture_has_one_failure_and_clean_git_state(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            output = Path(temporary_directory) / "demo"
            MODULE.prepare(output)

            result = subprocess.run(
                ("python3", "-m", "unittest", "discover", "-v"),
                cwd=output,
                capture_output=True,
                check=False,
                text=True,
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("FAILED (failures=1)", result.stderr)

            status = subprocess.run(
                ("git", "status", "--short"),
                cwd=output,
                capture_output=True,
                check=True,
                text=True,
            )
            self.assertEqual(status.stdout, "")

    def test_existing_destination_is_never_overwritten(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            output = Path(temporary_directory) / "existing"
            output.mkdir()
            marker = output / "keep.txt"
            marker.write_text("keep", encoding="utf-8")

            with self.assertRaises(FileExistsError):
                MODULE.prepare(output)
            self.assertEqual(marker.read_text(encoding="utf-8"), "keep")


if __name__ == "__main__":
    unittest.main()
