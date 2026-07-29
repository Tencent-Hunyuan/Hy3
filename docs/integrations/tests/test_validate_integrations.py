from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "validate_integrations.py"
SPEC = importlib.util.spec_from_file_location("validate_integrations", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class IntegrationBundleTests(unittest.TestCase):
    def test_bundle_is_self_consistent(self) -> None:
        self.assertEqual(MODULE.run(), [])


if __name__ == "__main__":
    unittest.main()
