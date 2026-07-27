#!/usr/bin/env sh
set -eu

SERVER_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
VENV_ROOT="$SERVER_ROOT/.venv"
PYTHON_BIN="${PYTHON:-python3}"

"$PYTHON_BIN" -m venv "$VENV_ROOT"
"$VENV_ROOT/bin/python" -m pip install --upgrade pip
"$VENV_ROOT/bin/python" -m pip install "$SERVER_ROOT"

if [ ! -f "$SERVER_ROOT/.env" ]; then
  cp "$SERVER_ROOT/.env.example" "$SERVER_ROOT/.env"
  echo "Created $SERVER_ROOT/.env. Add your HY3_API_KEY before starting a client."
fi

"$VENV_ROOT/bin/hy3-mcp" doctor
echo "Hy3 MCP installed. Reload your MCP client, trust the server, and enable its tools."
