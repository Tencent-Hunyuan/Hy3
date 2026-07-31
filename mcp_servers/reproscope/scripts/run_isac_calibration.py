"""Evaluate an explicitly labelled, offline ISAC calibration fixture."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from hy3_reproscope_mcp.profiles.isac_phy import (
    ISAC_PROFILE_VERSION,
    evaluate_isac_calibration,
    load_calibration_cases,
)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--fixture",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "evals" / "synthetic_isac_calibration.json",
        help="Explicitly labelled ISAC calibration fixture.",
    )
    parser.add_argument("--output", type=Path, help="Optional path for the JSON report.")
    return parser


def main() -> None:
    args = _parser().parse_args()
    payload = json.loads(args.fixture.resolve().read_text(encoding="utf-8"))
    cases = load_calibration_cases(payload)
    profile_version = payload["profile_version"]
    if profile_version != ISAC_PROFILE_VERSION:
        raise ValueError(
            f"Calibration fixture profile_version {profile_version!r} does not match "
            f"the installed ISAC profile {ISAC_PROFILE_VERSION!r}."
        )
    report = evaluate_isac_calibration(
        cases,
        profile_version=profile_version,
    )
    rendered = json.dumps(report.model_dump(mode="json"), ensure_ascii=False, indent=2)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
