"""Command-line entry point for the stdio MCP server."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from . import __version__


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hy3-misconception-tutor",
        description="Run the Hy3 Misconception Tutor MCP server over stdio.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_argument(
        "--check-config",
        action="store_true",
        help="validate the effective configuration without starting the server",
    )
    return parser


def _check_config() -> int:
    # Keep configuration imports out of --version, and use the same parser and
    # defaults as the running server instead of maintaining a second contract.
    from .config import ConfigError, Settings

    try:
        settings = Settings.from_env()
    except ConfigError as exc:
        print(f"Configuration is invalid: {exc}", file=sys.stderr)
        return 2

    summary = settings.check_summary()
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if not settings.allowed_roots:
        print(
            "Warning: HY3_ALLOWED_ROOTS is not set; document import is disabled.",
            file=sys.stderr,
        )
    return 0


def _run_stdio_server() -> int:
    # Importing the server can initialize API and storage dependencies, so keep
    # it out of lightweight commands such as --version and --check-config.
    from .server import mcp

    mcp.run(transport="stdio")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.check_config:
        return _check_config()
    return _run_stdio_server()


if __name__ == "__main__":
    raise SystemExit(main())
