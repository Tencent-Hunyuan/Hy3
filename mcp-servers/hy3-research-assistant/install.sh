#!/usr/bin/env bash
# One-click install script for hy3-research-assistant-mcp (Unix/macOS/Linux)
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "==> Installing hy3-research-assistant-mcp ..."

if command -v uv &>/dev/null; then
    uv pip install -e .
    echo "==> Installed with uv. Run: hy3-research-assistant-mcp"
elif command -v pip &>/dev/null; then
    pip install -e .
    echo "==> Installed with pip. Run: hy3-research-assistant-mcp"
else
    echo "Error: neither 'uv' nor 'pip' found. Install Python 3.10+ first."
    exit 1
fi

if [ ! -f .env ]; then
    cp .env.example .env
    echo "==> Created .env from .env.example — edit HY3_API_KEY before use."
fi

echo ""
echo "==> Quick start:"
echo "    export \$(grep -v '^#' .env | xargs)"
echo "    hy3-research-assistant-mcp"
echo ""
echo "==> Or add configs/codebuddy.mcp.json to your project as .mcp.json"
echo "==> Or add configs/cursor.mcp.json to ~/.cursor/mcp.json"
