#!/usr/bin/env sh
set -eu

PROJECT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
ENV_FILE="${DATA_ANALYSIS_ENV_FILE:-$PROJECT_DIR/.env.local}"
SERVER="$PROJECT_DIR/.venv/bin/hy3-data-analysis-mcp"

if [ -f "$ENV_FILE" ]; then
  set -a
  . "$ENV_FILE"
  set +a
fi

TOKEN_FILE="${HY3_TOKEN_FILE:-$PROJECT_DIR/.hy3.token}"
if [ -f "$TOKEN_FILE" ] && [ -z "${HY3_API_KEY:-}" ]; then
  IFS= read -r HY3_API_KEY < "$TOKEN_FILE"
  export HY3_API_KEY
fi

: "${HY3_API_BASE:=https://tokenhub.tencentmaas.com/v1}"
: "${HY3_MODEL:=hy3}"
: "${DATA_ANALYSIS_ALLOWED_ROOTS:=$PROJECT_DIR/examples}"
export HY3_API_BASE HY3_MODEL DATA_ANALYSIS_ALLOWED_ROOTS

if [ ! -x "$SERVER" ]; then
  echo "Server is not installed. Run ./scripts/install.sh first." >&2
  exit 1
fi

exec "$SERVER"
