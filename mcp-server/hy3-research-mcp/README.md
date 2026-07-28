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
pip install .            # or: uv pip install .
# PDF support:  pip install ".[pdf]"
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

*(GIF: calling deep_research / review_code from CodeBuddy and Cursor.)*

## Security notes

- No API key is hardcoded anywhere; everything comes from environment variables injected by the MCP client.
- All logs go to stderr — stdout is reserved for MCP JSON-RPC framing.
- `analyze_document` / `review_code` only read files explicitly passed by the client; nothing is written to disk.

## License

Apache License 2.0, same as Hy3.
