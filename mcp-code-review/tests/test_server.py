import asyncio
import os
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from hy3_code_review_mcp.server import TOOLS, _handle_call_tool  # noqa: E402


class ServerTests(unittest.TestCase):
    def test_tools_are_registered(self) -> None:
        self.assertEqual(
            [tool.name for tool in TOOLS],
            [
                "collect_git_diff",
                "review_diff_with_hy3",
                "explain_review_finding",
                "generate_review_report",
            ],
        )

    def test_review_tool_works_in_dry_run(self) -> None:
        old = os.environ.get("HY3_DRY_RUN")
        os.environ["HY3_DRY_RUN"] = "1"
        try:
            result = asyncio.run(
                _handle_call_tool(
                    "review_diff_with_hy3",
                    {
                        "diff": "diff --git a/app.py b/app.py\n+print('hello')\n",
                        "project_context": "server test",
                    },
                )
            )
        finally:
            if old is None:
                os.environ.pop("HY3_DRY_RUN", None)
            else:
                os.environ["HY3_DRY_RUN"] = old

        self.assertEqual(result[0].type, "text")
        self.assertIn("[dry-run]", result[0].text)
        self.assertIn("server test", result[0].text)


if __name__ == "__main__":
    unittest.main()
