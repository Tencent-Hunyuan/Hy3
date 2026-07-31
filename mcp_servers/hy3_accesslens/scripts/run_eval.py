"""Run the checked-in deterministic AccessLens evaluation case."""

from __future__ import annotations

import json
from pathlib import Path

from hy3_accesslens import AccessLensService, Settings

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
SITE_ROOT = PACKAGE_ROOT / "examples" / "site"


def main() -> None:
    service = AccessLensService(Settings(allowed_roots=(SITE_ROOT,)))
    before = service.scan_file(SITE_ROOT / "before.html")
    after = service.scan_file(SITE_ROOT / "after.html")
    comparison = service.compare_files(
        SITE_ROOT / "before.html", SITE_ROOT / "after.html"
    )
    checks = {
        "before_has_findings": len(before.findings) > 0,
        "after_has_no_findings": len(after.findings) == 0,
        "comparison_improved": comparison.verdict == "improved",
        "no_introduced_rules": not comparison.introduced_rules,
    }
    result = {
        "case": "checkout-static-repair",
        "before_findings": len(before.findings),
        "after_findings": len(after.findings),
        "resolved_rules": comparison.resolved_rules,
        "introduced_rules": comparison.introduced_rules,
        "verdict": comparison.verdict,
        "checks": checks,
        "passed": all(checks.values()),
    }
    print(json.dumps(result, indent=2))
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
