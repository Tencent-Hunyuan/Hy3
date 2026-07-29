from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

API_DIR = Path(__file__).resolve().parents[1]
SCRIPTS = sorted(API_DIR.glob("0*.py"))


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda path: path.stem)
def test_every_example_runs_offline(script: Path) -> None:
    completed = subprocess.run(
        [sys.executable, str(script), "--demo"],
        check=False,
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert completed.returncode == 0, completed.stderr
    assert completed.stdout.strip()
    assert "Traceback" not in completed.stderr
