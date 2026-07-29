#!/usr/bin/env python3
"""复制统一演示项目，并创建可审计的临时 Git 仓库。"""

from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "demo" / "fixture"


def prepare(output: Path) -> None:
    """复制 fixture；为避免误删数据，只接受尚不存在的目标路径。"""
    if output.exists():
        raise FileExistsError(f"目标已存在，请换一个新目录：{output}")

    shutil.copytree(FIXTURE, output)
    commands = (
        ("git", "init", "-q"),
        ("git", "config", "user.name", "Hy3 Demo"),
        ("git", "config", "user.email", "hy3-demo@example.invalid"),
        ("git", "add", "."),
        ("git", "commit", "-qm", "test: add reproducible failing fixture"),
    )
    for command in commands:
        subprocess.run(command, cwd=output, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    prepare(args.output.resolve())
    print(args.output.resolve())


if __name__ == "__main__":
    main()
