#!/usr/bin/env bash
# Record the headless demo as an asciinema cast, then (optionally) convert to GIF.
#
# Prereqs:
#   - asciinema  (https://asciinema.org)  -> `brew install asciinema` / `pip install asciinema`
#   - env vars:  HY3_BASE_URL, HY3_API_KEY, SEARCH_API_KEY  (export them first)
#
# Usage:
#   export HY3_BASE_URL=... HY3_API_KEY=... SEARCH_API_KEY=...
#   bash scripts/record_demo.sh            # produces assets/demo.cast
#   bash scripts/record_demo.sh --gif     # also converts to assets/demo.gif (needs `agg`)
#
# Convert .cast -> .gif later with:  npx asciinema2gif assets/demo.cast assets/demo.gif
# or:  docker run --rm -v "$PWD":/data asciinema/agg assets/demo.cast assets/demo.gif
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(dirname "$here")"
cast="$root/assets/demo.cast"

if [ -z "${HY3_BASE_URL:-}" ]; then
  echo "ERROR: set HY3_BASE_URL, HY3_API_KEY and SEARCH_API_KEY first." >&2
  exit 2
fi

echo "Recording demo to $cast ..."
asciinema rec "$cast" -c "python '$here/demo_session.py'"

if [ "${1:-}" = "--gif" ]; then
  echo "Converting to GIF (assets/demo.gif) via asciinema/agg ..."
  if command -v agg >/dev/null 2>&1; then
    agg "$cast" "$root/assets/demo.gif"
  else
    echo "agg not found. Install with: npm i -g asciinema2gif  (or use Docker asciinema/agg)"
    echo "Then run: npx asciinema2gif '$cast' '$root/assets/demo.gif'"
  fi
fi
echo "Done. Drop assets/demo.gif into the README demo section."
