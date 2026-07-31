#!/usr/bin/env bash
# One-click install for hy3-research-mcp (Linux / macOS).
set -euo pipefail
cd "$(dirname "$0")"

PY="${PYTHON:-python3}"

if command -v uv >/dev/null 2>&1; then
  echo "[install] using uv"
  uv venv .venv --python 3.12 2>/dev/null || uv venv .venv
  uv pip install --python .venv/bin/python ".[pdf]"
else
  echo "[install] using $PY venv + pip"
  "$PY" -m venv .venv
  .venv/bin/pip install --upgrade pip -q
  .venv/bin/pip install ".[pdf]"
fi

echo
echo "[install] done. Configure your MCP client with:"
echo "  command: $(pwd)/.venv/bin/hy3-research-mcp"
echo "  env:     HY3_BASE_URL=http://127.0.0.1:8000/v1  (required)"
echo "           SEARCH_API_KEY=<tavily-or-bocha-key>   (for search tools)"
echo "See examples/ for ready-made client configs."
