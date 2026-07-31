# Demo assets

Place the recorded demo here:

- `demo.gif` — the screen-capture GIF referenced by `README.md` (issue requirement).
- `demo.cast` — optional asciinema recording produced by `scripts/record_demo.sh`.
- `demo_transcript.md` — optional text transcript produced by
  `python scripts/demo_session.py --out assets/demo_transcript.md`.

## How to produce `demo.gif` (no GUI client required)

```bash
export HY3_BASE_URL=...      # your Hy3 OpenAI-compatible endpoint
export HY3_API_KEY=...       # EMPTY for local vLLM/SGLang
export SEARCH_API_KEY=...    # Tavily / Bocha key (for deep_research)

# headless terminal recording -> assets/demo.cast
bash scripts/record_demo.sh

# convert to GIF (pick one)
npx asciinema2gif assets/demo.cast assets/demo.gif
# or:  docker run --rm -v "$PWD":/data asciinema/agg assets/demo.cast assets/demo.gif
```

See `DEMO_GUIDE.md` for the full recording runbook (GUI clients, exact prompts,
GIF conversion, and the acceptance checklist).
