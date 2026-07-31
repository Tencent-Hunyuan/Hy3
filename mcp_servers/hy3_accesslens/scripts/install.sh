#!/usr/bin/env sh
set -eu

PACKAGE_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
PYTHON_BIN=${PYTHON_BIN:-python3}
cd "$PACKAGE_ROOT"

"$PYTHON_BIN" -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install .

printf 'Hy3 AccessLens installed. MCP command:\n%s\n' \
  "$PACKAGE_ROOT/.venv/bin/python -m hy3_accesslens"
