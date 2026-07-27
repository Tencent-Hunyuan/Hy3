from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .config import Settings
from .server import mcp


def doctor() -> int:
    settings = Settings.from_environment()
    errors = settings.validate()
    report = {
        "base_url": settings.base_url,
        "api_key_configured": bool(settings.api_key and settings.api_key != "EMPTY"),
        "model": settings.model,
        "reasoning_effort": settings.reasoning_effort,
        "status": "ok" if not errors else "error",
        "errors": errors,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="hy3-mcp", description="Run the Hy3 stdio MCP server")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "command",
        nargs="?",
        choices=("serve", "doctor"),
        default="serve",
        help="serve over stdio (default), or validate environment configuration",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.command == "doctor":
        raise SystemExit(doctor())
    try:
        mcp.run(transport="stdio")
    except KeyboardInterrupt:
        sys.exit(130)
