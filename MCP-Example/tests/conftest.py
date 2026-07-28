"""Shared pytest fixtures."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from hy3_population_mcp.data_loader import PopulationDataCatalog  # noqa: E402


@pytest.fixture(scope="session")
def catalog() -> PopulationDataCatalog:
    return PopulationDataCatalog(PROJECT_ROOT / "data" / "population")
