"""Backward-compatible entry point for running from a source checkout."""

import os
import sys
from importlib import import_module
from pathlib import Path

server_root = Path(__file__).parent
sys.path.insert(0, str(server_root / "src"))
os.environ.setdefault("HY3_ENV_FILE", str(server_root / ".env"))

main = import_module("hy3_mcp.cli").main


if __name__ == "__main__":
    main()
