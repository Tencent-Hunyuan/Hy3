# hy3-research-mcp

[中文文档](./README_CN.md) | English

An MCP (Model Context Protocol) server powered by **[Hy3](https://github.com/Tencent-Hunyuan/Hy3)** — Tencent's 295B MoE reasoning & agent model. Plug it into any MCP-capable client (CodeBuddy / WorkBuddy / Cursor / Cline / …) and get deep research, document Q&A, and code review tools backed by Hy3, with zero extra glue code.

> Built for [Tencent-Hunyuan/Hy3 issue #3](https://github.com/Tencent-Hunyuan/Hy3/issues/3) (2026 犀牛鸟开源人才培养活动).

## Features (4 tools)

| Tool | What it does | Hy3 reasoning |
|------|--------------|---------------|
| `web_search` | Raw web retrieval (Tavily / Bocha), returns title/URL/snippet JSON | — (no LLM) |
| `deep_research` | Search the web → Hy3 analyzes sources → markdown report with `[n]` citations | `high` / `low` |
| `analyze_document` | Parse a local file (txt/md/json/csv/diff/code/pdf) → grounded Q&A | configurable |
| `review_code` | Review a git diff hunk-by-hunk → findings grouped by severity with fixes | `high` |

External data sources: **web search API** (Tavily or Bocha) + **local file reading** — exactly the 1~2 extra sources suggested by the issue. All core inference is done by Hy3 through its OpenAI-compatible API (`reasoning_effort`: `no_think` / `low` / `high`).

## Architecture

```
MCP client (CodeBuddy / WorkBuddy / Cursor / Cline)
        │  JSON-RPC over stdio
        ▼
hy3-research-mcp  (Python, FastMCP)
   ├─ web_search ──────────► Tavily / Bocha API
   ├─ deep_research ───┐
   ├─ analyze_document ├───► Hy3Client ──► Hy3 OpenAI-compatible API
   └─ review_code ─────┘        (vLLM / SGLang, HY3_BASE_URL)
```

## Prerequisites

1. **Python ≥ 3.10** and preferably [uv](https://docs.astral.sh/uv/).
2. **A running Hy3 OpenAI-compatible endpoint.** Any of:
   - Local [vLLM](https://github.com/Tencent-Hunyuan/Hy3#vllm) / [SGLang](https://github.com/Tencent-Hunyuan/Hy3#sglang) deployment (see the Hy3 README), or
   - Any hosted endpoint that serves Hy3 with an OpenAI-compatible `/v1` API.
3. *(Optional, for search tools)* a free [Tavily](https://tavily.com) or [Bocha](https://open.bochaai.com) API key.

## Installation

### Option A — one-liner with uvx (recommended, no install step)

MCP clients can launch the server directly from git:

```bash
uvx --from "git+https://github.com/TPJHtpjh/Hy3-MCP.git@rhinobird2026#subdirectory=mcp-server/hy3-research-mcp" hy3-research-mcp
```

### Option B — local clone

```bash
git clone -b rhinobird2026 https://github.com/TPJHtpjh/Hy3-MCP.git
cd Hy3-MCP/mcp-server/hy3-research-mcp
pip install .            # or: uv pip install .   (PDF support is included)
hy3-research-mcp         # starts in stdio mode
```

### Option C — install scripts

```bash
./install.sh             # Linux / macOS
powershell -File install.ps1   # Windows
```

## Configuration (environment variables — never hardcoded)

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `HY3_BASE_URL` | **yes** | — | OpenAI-compatible endpoint, e.g. `http://127.0.0.1:8000/v1` |
| `HY3_API_KEY` | no | `EMPTY` | API key; local vLLM/SGLang accepts any value |
| `HY3_MODEL` | no | `hy3` | Served model name |
| `HY3_TEMPERATURE` | no | `0.9` | Official recommended sampling temperature |
| `HY3_TOP_P` | no | `1.0` | Official recommended top_p |
| `HY3_TIMEOUT` | no | `300` | Per-request timeout (seconds) |
| `SEARCH_PROVIDER` | no | `tavily` | `tavily` or `bocha` |
| `SEARCH_API_KEY` | for search tools | — | Search API key |

See [.env.example](./.env.example).

## Client setup

### CodeBuddy / WorkBuddy (project-level)

Copy [examples/codebuddy.mcp.json](./examples/codebuddy.mcp.json) into your project as `.mcp.json` (or merge into `~/.workbuddy/mcp.json` for WorkBuddy), or add via CLI:

```bash
codebuddy mcp add hy3-research \
  -e HY3_BASE_URL=http://127.0.0.1:8000/v1 \
  -e HY3_API_KEY=EMPTY \
  -e SEARCH_API_KEY=tvly-xxx \
  -- uvx --from "git+https://github.com/TPJHtpjh/Hy3-MCP.git@rhinobird2026#subdirectory=mcp-server/hy3-research-mcp" hy3-research-mcp
```

**Runnable demo prompts:**

> Use the `deep_research` tool of hy3-research to research "inference cost optimization for MoE models" and give cited conclusions.

> Use `review_code` on the diff file `examples/sample.diff` with focus=security.

> Use `analyze_document` to answer "How many experts does Hy3 activate per token?" from `examples/sample.md`.

### Cursor

Copy [examples/cursor.mcp.json](./examples/cursor.mcp.json) to `.cursor/mcp.json` in your project (or `~/.cursor/mcp.json` globally), then enable the server in Cursor Settings → MCP.

### Cline

Merge [examples/cline_settings.json](./examples/cline_settings.json) into Cline's `cline_mcp_settings.json` (open via Cline → MCP Servers → Configure).

### Secrets from `.env` (recommended — keep keys out of the config file)

The server loads secrets from a `.env` file automatically, so you never put API
keys inside the MCP client config. Resolution order (first hit wins; existing
process env is never overridden):

1. explicit path in `HY3_ENV_FILE`
2. a `.env` in the current/launch directory, walking upward
3. `~/.config/hy3-research-mcp/.env` and `~/.hy3-research-mcp.env` (your home dir)

Copy the template and fill in your values:

```bash
cp .env.example .env   # then edit .env: HY3_BASE_URL, HY3_API_KEY, HY3_MODEL, SEARCH_API_KEY
```

A minimal client config then needs **no `env` block at all**:

```json
{
  "mcpServers": {
    "hy3-research": { "command": "hy3-research-mcp", "args": [] }
  }
}
```

Place this as:
- **WorkBuddy** — `.mcp.json` (project root) or merge into `~/.workbuddy/mcp.json`
- **Trae** — `mcp.json` (project root) or `~/.trae/mcp.json`

Make sure the `hy3-research-mcp` command is on PATH by installing the package
first: `pip install .` (or `pip install dist/hy3_research_mcp-0.1.0-py3-none-any.whl`).

> The server **starts and lists tools even before credentials are set** — it
> validates lazily, so each Hy3-backed tool returns a clear "not configured"
> message only when you actually call it. This keeps client connection tests green.

> Prebuilt files are already provided: `mcp.json` (portable, secret-free) and
> `.env.example` (template). Ready-to-use `.workbuddy/mcp.json` and `.trae/mcp.json`
> are also included in this repo.

## Quick verification without a client

```bash
# with the MCP Inspector (needs Node.js):
npx @modelcontextprotocol/inspector \
  -e HY3_BASE_URL=http://127.0.0.1:8000/v1 \
  uvx --from "git+https://github.com/TPJHtpjh/Hy3-MCP.git@rhinobird2026#subdirectory=mcp-server/hy3-research-mcp" hy3-research-mcp

# or the built-in stdio smoke test (lists tools over real stdio):
python scripts/smoke_stdio.py
```

## Development & tests

```bash
pip install -e ".[dev]"
pytest            # all external calls are mocked; no GPU / network needed
```

## Demo

![demo](./assets/demo.gif)

*(GIF: headless demo session driving `deep_research`, `review_code`, and `analyze_document`.)*

> **About the bundled `demo.gif`:** it was generated from a headless demo session
> (`scripts/demo_session.py`) and rendered with `scripts/make_demo_gif.py`. The server
> is fully Hy3-ready — point `HY3_BASE_URL` at your Hy3 deployment (e.g. `hy3` on
> vLLM/SGLang), set `HY3_MODEL=hy3`, and re-run both scripts to reproduce the demo
> powered by Hy3.

See [DEMO_GUIDE.md](./DEMO_GUIDE.md) for the full recording runbook (env vars,
headless session path, per-client prompts, and GIF tooling). Real MCP client
compatibility is proven by `python scripts/validate_clients.py`, which exercises
the server with **two distinct MCP clients** end-to-end (details below). You only
need a reachable `HY3_BASE_URL` + key — no local model required.

### Real-client screen recordings (WorkBuddy + Trae)

Beyond the headless GIF above, the server was driven live from **two real MCP
clients**, each recorded end-to-end (≈2–3 min). The recordings and a written
summary of every tool call are included in the repo:

| Client | Recording | What it shows |
|--------|-----------|---------------|
| WorkBuddy | [`assets/demo_workbuddy.mp4`](./assets/demo_workbuddy.mp4) | all 4 tools driven by the demo prompt |
| Trae | [`assets/demo_trae.mp4`](./assets/demo_trae.mp4) | all 4 tools driven by the demo prompt |

Full per-tool results (inputs, outputs, citations) are written up in
[`hy3_research_demo_summary.md`](./hy3_research_demo_summary.md), and the
copy-paste demo prompt lives in [`examples/demo_prompt.md`](./examples/demo_prompt.md).

### Two-client end-to-end validation

`scripts/validate_clients.py` launches the server over real stdio and talks to it
with **two independent MCP clients**, asserting the same 4 tools are discovered
and that tools can be invoked with real responses:

1. **Client A — official MCP Python SDK** (`mcp.client.stdio` + `ClientSession`,
   the same stack CodeBuddy / WorkBuddy / Cline / Claude Desktop use).
2. **Client B — hand-rolled JSON-RPC stdio client** (a minimal implementation of
   the MCP wire protocol: `initialize` → `tools/list` → `tools/call`), proving
   compatibility at the protocol level, independent of any SDK.

Both clients must pass for the check to succeed. Run it with:

```bash
python scripts/validate_clients.py
```

## Security notes

- No API key is hardcoded anywhere; secrets come from a local `.env` (or the client's environment), never from the MCP config file.
- All logs go to stderr — stdout is reserved for MCP JSON-RPC framing.
- `analyze_document` / `review_code` only read files explicitly passed by the client; nothing is written to disk.

## License

Apache License 2.0, same as Hy3.
