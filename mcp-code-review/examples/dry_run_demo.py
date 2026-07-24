from __future__ import annotations

import os
import tempfile
from pathlib import Path

from hy3_code_review_mcp.core import collect_git_diff, generate_review_report, review_diff_with_hy3


def _run(command: list[str], cwd: Path) -> None:
    import subprocess

    subprocess.run(command, cwd=cwd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def main() -> None:
    os.environ["HY3_DRY_RUN"] = "1"

    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        _run(["git", "-c", "init.defaultBranch=main", "init"], repo)
        source = repo / "calculator.py"
        source.write_text(
            "def divide(a, b):\n"
            "    return a / b\n",
            encoding="utf-8",
        )
        _run(["git", "add", "calculator.py"], repo)

        diff = collect_git_diff(str(repo), staged=True)
        findings = review_diff_with_hy3(
            diff,
            project_context="Small Python utility package.",
            focus="runtime errors and missing tests",
        )
        report = generate_review_report(
            review_findings=findings,
            diff_summary="Adds a divide helper.",
            project_context="Small Python utility package.",
        )

    print("=== collected diff ===")
    print(diff)
    print("\n=== dry-run review prompt ===")
    print(findings)
    print("\n=== dry-run report prompt ===")
    print(report)


if __name__ == "__main__":
    main()
