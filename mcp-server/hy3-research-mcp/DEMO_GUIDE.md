# Demo recording guide (hy3-research-mcp)

This guide prepares everything needed to record the demo GIF required by
[Tencent-Hunyuan/Hy3 issue #3](https://github.com/Tencent-Hunyuan/Hy3/issues/3).
The **only** thing you must supply is a reachable Hy3 endpoint — everything else
is already in the repo.

## What you provide

| Variable | Where it comes from |
|----------|---------------------|
| `HY3_BASE_URL` | your Hy3 OpenAI-compatible endpoint (hosted or local vLLM/SGLang) |
| `HY3_API_KEY` | the endpoint key (`EMPTY` for local vLLM/SGLang) |
| `SEARCH_API_KEY` | a free [Tavily](https://tavily.com) or [Bocha](https://open.bochaai.com) key |

> No local model deployment is required — a hosted endpoint is fine.

## Path A — Headless terminal recording (recommended, no GUI client)

Works in any terminal; produces a clean, repeatable cast/GIF.

```bash
cd mcp-server/hy3-research-mcp
export HY3_BASE_URL=... HY3_API_KEY=... SEARCH_API_KEY=...

# 1) preview the transcript (optional)
python scripts/demo_session.py

# 2) record it
bash scripts/record_demo.sh            # -> assets/demo.cast

# 3) convert .cast to .gif (pick one)
npx asciinema2gif assets/demo.cast assets/demo.gif
# or: docker run --rm -v "$PWD":/data asciinema/agg assets/demo.cast assets/demo.gif
```

The `demo_session.py` script runs the three showcase tools in order:
`deep_research` → `review_code` (on `examples/sample.diff`) → `analyze_document`
(on `examples/sample.md`), and prints a ready-to-capture transcript.

## Path B — Record inside a real MCP client (GUI)

Use this if you prefer a "chat with the agent" style recording (Cursor /
CodeBuddy / WorkBuddy / Cline).

1. Add the server using `examples/<client>.mcp.json` (fill in your env vars).
   Enable it in the client's MCP settings.
2. Restart / reconnect the client so the 4 tools appear.
3. Run these three prompts (copy verbatim):

   > Use the `deep_research` tool of hy3-research to research
   > "inference cost optimization for Mixture-of-Experts (MoE) models"
   > and give cited conclusions.

   > Use `review_code` on the diff file `examples/sample.diff` with focus=security.

   > Use `analyze_document` to answer "How many experts does Hy3 activate per token?"
   > from `examples/sample.md`.

4. Capture the conversation with **ScreenToGif** (Windows), **LICEcap**, or **OBS**.
   Export as `assets/demo.gif` (width ≤ 600px, < 10 MB).

## GIF tooling cheat-sheet

| Tool | Install | Use |
|------|---------|-----|
| asciinema | `pip install asciinema` | record terminal → `.cast` |
| asciinema2gif | `npm i -g asciinema2gif` | `.cast` → `.gif` |
| asciinema/agg | `docker run asciinema/agg` | `.cast` → `.gif` (Docker) |
| ScreenToGif | https://www.screentogif.com | GUI screen → `.gif` |

## Acceptance checklist (map to the issue)

- [ ] GIF shows `deep_research` returning a cited markdown report
- [ ] GIF shows `review_code` returning severity-grouped findings
- [ ] GIF shows `analyze_document` answering from `sample.md`
- [ ] Demonstrated in ≥ 2 MCP clients (e.g. CodeBuddy/WorkBuddy + Cursor)
- [ ] No API key visible in the recording (use env injection, never hardcode)
