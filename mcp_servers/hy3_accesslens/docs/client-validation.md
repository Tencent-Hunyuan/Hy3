# Client validation record

This file separates reproducible protocol evidence from environment-dependent native
client and live-model evidence.

## Reproducible in a clean checkout

| Layer | Command | What it proves |
| --- | --- | --- |
| MCP stdio | `python scripts/stdio_smoke.py` | A real MCP subprocess initializes, advertises four tools, and handles a tool call. |
| Deterministic evaluation | `python scripts/run_eval.py` | The before/after fixture is scanned and compared without model output. |
| Automated suite | `python -m pytest` | Scanner, safety, adapter, service, and stdio contracts. |

## Native MCP client recipes

The repository supplies project-level templates for:

- CodeBuddy: `examples/clients/codebuddy.mcp.json`
- Cursor: `examples/clients/cursor.mcp.json`
- Codex: `examples/clients/codex.config.toml`

For CodeBuddy, use `codebuddy mcp list` or `/mcp`, then invoke
`accesslens_scan_file` against `examples/site/before.html`. For Cursor Agent, use
`cursor-agent mcp list` and `cursor-agent mcp list-tools hy3-accesslens` before the same
prompt.

## Evidence status for this revision

| Evidence | Status |
| --- | --- |
| Python MCP SDK stdio handshake, four-tool discovery, and scan call | Verified locally on 2026-07-31 |
| Deterministic before/after evaluation (12 -> 0 covered findings) | Verified locally on 2026-07-31 |
| Hy3 response validation with fixture adapter | Verified in tests; not a live API claim |
| Cursor Agent `2026.07.23-e383d2b` connection and four-tool discovery | Verified locally; transcript in `docs/validation/cursor-agent.txt` |
| CodeBuddy CLI `2.131.0` server health | Verified locally as `Connected`; transcript in `docs/validation/codebuddy-cli.txt` |
| Live Hy3 endpoint invocation | Pending a real endpoint/key |
| CodeBuddy model-mediated tool invocation | Pending authenticated client session |
| Cursor model-mediated tool invocation | Pending authenticated client session |
| Native-client GIF/video | Pending native client session |

Never replace a pending row with fixture output. Add the client version, operating
system, exact command or prompt, redacted output, and recording path when performing a
real validation run.
