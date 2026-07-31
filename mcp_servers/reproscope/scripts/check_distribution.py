"""Check release archives for required package data and forbidden local files."""

from __future__ import annotations

import argparse
import tarfile
import zipfile
from pathlib import Path

FORBIDDEN_PARTS = {
    ".env",
    ".venv",
    ".vscode",
    ".pytest_cache",
    "__pycache__",
    "build",
    "dist",
}
REQUIRED_PACKAGE_DATA = {
    "profiles/isac_phy/data/assumptions.json",
    "profiles/isac_phy/data/metrics.json",
    "profiles/isac_phy/data/risk_rules.json",
    "profiles/isac_phy/data/taxonomy.json",
}


def _archive_names(path: Path) -> list[str]:
    if path.suffix == ".whl":
        with zipfile.ZipFile(path) as archive:
            return archive.namelist()
    if path.name.endswith(".tar.gz"):
        with tarfile.open(path, "r:gz") as archive:
            return archive.getnames()
    raise ValueError(f"Unsupported distribution archive: {path.name}")


def _relative_package_data(names: list[str]) -> set[str]:
    result: set[str] = set()
    marker = "hy3_reproscope_mcp/"
    for name in names:
        if marker in name:
            result.add(name.split(marker, 1)[1])
    return result


def check_archive(path: Path) -> None:
    names = _archive_names(path)
    forbidden = [name for name in names if any(part in FORBIDDEN_PARTS for part in Path(name).parts)]
    if forbidden:
        raise ValueError(f"Forbidden local files in {path.name}: {', '.join(sorted(forbidden))}")
    if any(name.endswith(".pyc") for name in names):
        raise ValueError(f"Python bytecode found in {path.name}")
    if path.suffix == ".whl":
        missing = sorted(REQUIRED_PACKAGE_DATA - _relative_package_data(names))
        if missing:
            raise ValueError(f"Missing wheel package data in {path.name}: {', '.join(missing)}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("dist", type=Path)
    parser.add_argument("--version", default="0.15.0")
    args = parser.parse_args()
    wheel_name = f"-{args.version}-"
    sdist_name = f"-{args.version}.tar.gz"
    archives = sorted(
        [
            *args.dist.glob(f"*{wheel_name}*.whl"),
            *args.dist.glob(f"*{sdist_name}"),
        ]
    )
    if not archives:
        raise SystemExit(f"No {args.version} wheel or sdist found in {args.dist}")
    for archive in archives:
        check_archive(archive)
    print(f"checked {len(archives)} distribution archives")


if __name__ == "__main__":
    main()
