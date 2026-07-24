import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from hy3_code_review_mcp.core import (  # noqa: E402
    collect_git_diff,
    normalize_reasoning,
    review_diff_with_hy3,
    truncate_text,
)


class CoreTests(unittest.TestCase):
    def test_normalize_reasoning_defaults_unknown_values(self) -> None:
        self.assertEqual(normalize_reasoning("high"), "high")
        self.assertEqual(normalize_reasoning("unexpected"), "no_think")
        self.assertEqual(normalize_reasoning(None), "no_think")

    def test_truncate_text_marks_truncated_content(self) -> None:
        text, truncated = truncate_text("abcdef" * 20, max_chars=50)
        self.assertTrue(truncated)
        self.assertIn("truncated", text)

    def test_review_diff_dry_run_returns_prompt_preview(self) -> None:
        old = os.environ.get("HY3_DRY_RUN")
        os.environ["HY3_DRY_RUN"] = "1"
        try:
            output = review_diff_with_hy3(
                "diff --git a/a.py b/a.py\n+print('hello')\n",
                project_context="tiny test repo",
            )
        finally:
            if old is None:
                os.environ.pop("HY3_DRY_RUN", None)
            else:
                os.environ["HY3_DRY_RUN"] = old
        self.assertIn("[dry-run]", output)
        self.assertIn("tiny test repo", output)

    def test_collect_git_diff_reads_staged_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(
                ["git", "-c", "init.defaultBranch=main", "init"],
                cwd=repo,
                check=True,
                stdout=subprocess.PIPE,
            )
            (repo / "hello.py").write_text("print('hello')\n", encoding="utf-8")
            subprocess.run(["git", "add", "hello.py"], cwd=repo, check=True, stdout=subprocess.PIPE)

            diff = collect_git_diff(str(repo), staged=True)

        self.assertIn("hello.py", diff)
        self.assertIn("+print('hello')", diff)


if __name__ == "__main__":
    unittest.main()
