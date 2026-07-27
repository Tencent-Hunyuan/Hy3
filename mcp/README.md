<a href="README_CN.md">简体中文</a>&nbsp;｜&nbsp;English

# Hy3 Data Analyst — MCP Server

An [MCP](https://modelcontextprotocol.io) server that turns local **CSV/JSON**
data into **grounded, Hy3-powered analysis** and **chart recommendations**. Any
MCP-capable client (CodeBuddy / WorkBuddy / Cursor / Cline …) can plug it in and,
without writing any code, load a dataset, compute exact statistics, and ask
[Hy3](https://github.com/Tencent-Hunyuan/Hy3) to explain what the data means.

- **Runs locally over stdio** — no public deployment required.
- **No hardcoded secrets** — the Hy3 API key is passed via the `HY3_API_KEY`
  environment variable only.
- **Grounded by design** — the LLM reasons over statistics computed with pandas,
  not raw dumps, so answers cite real numbers instead of guessing.

> Built for the 犀牛鸟 2026 open-source activity (`rhinobird2026` branch).

## Tools

| Tool | Type | What it does |
|------|------|--------------|
| `load_dataset` | data | Load a local `.csv/.tsv/.json/.jsonl/.parquet` file; returns a `dataset_id` + schema summary. |
| `list_datasets` | data | List datasets loaded in the current session. |
| `profile_dataset` | data | Descriptive stats: dtypes, null/unique counts, `describe()`, top categories, correlations. |
| `query_dataset` | data | Safe groupby / aggregate / filter (`sum, mean, median, min, max, count, std, var, nunique`). No code execution. |
| `analyze_data` | **Hy3** | Builds a compact profile and asks Hy3 (reasoning_effort=high) for a grounded written analysis. |
| `describe_chart` | **Hy3** | Recommends chart(s) and returns a ready-to-render **Vega-Lite** spec. |

The first four tools are deterministic and need **no** API key — great for testing.
`analyze_data` and `describe_chart` call the Hy3 API and require `HY3_API_KEY`.

**External data source / tool:** local file reading (pandas) + a safe in-memory
query engine — no data leaves your machine except the compact statistics sent to
the Hy3 endpoint you configure.

## Requirements

- Python ≥ 3.10
- Access to a Hy3 OpenAI-compatible endpoint (Tencent-hosted API **or** a
  self-hosted vLLM/SGLang deployment — see [Hy3 deployment docs](https://github.com/Tencent-Hunyuan/Hy3#deployment)).
- [`uv`](https://docs.astral.sh/uv/)/`uvx` or `pipx` recommended for one-click install.

## Install (one-click, no publishing needed)

**Option A — `uvx` (recommended, zero install):** point your MCP client's command at

```bash
uvx --from "git+https://github.com/Tencent-Hunyuan/Hy3.git@rhinobird2026#subdirectory=mcp" hy3-data-analyst
```

**Option B — `pipx`:**

```bash
pipx install "git+https://github.com/Tencent-Hunyuan/Hy3.git@rhinobird2026#subdirectory=mcp"
hy3-data-analyst        # provides the console command
```

**Option C — local/dev:**

```bash
cd mcp
uv pip install -e ".[test]"   # or: pip install -e ".[test]"
hy3-data-analyst              # runs the stdio server
```

> **Before this PR is merged:** the upstream `Tencent-Hunyuan/Hy3` repo does not yet contain
> this code, so the git URLs above won't resolve until merge. Until then, use a **local path**
> (`uvx --from /path/to/mcp hy3-data-analyst`) or **your fork's branch**
> (`git+https://github.com/<your-user>/Hy3.git@feat/hy3-data-analyst-mcp#subdirectory=mcp`).

## Configuration (environment variables)

| Variable | Required | Default | Notes |
|----------|:---:|---------|-------|
| `HY3_API_KEY` | ✅ (for LLM tools) | — | Your Hy3 API key. **Never hardcoded.** |
| `HY3_BASE_URL` | | `https://tokenhub.tencentmaas.com/v1` | OpenAI-compatible base URL. Self-hosted: `http://127.0.0.1:8000/v1`. |
| `HY3_MODEL` | | `hy3` | Model id your endpoint serves. |
| `HY3_REASONING_EFFORT` | | `high` | `high` \| `low` \| `no_think`. Empty string disables the field. |
| `HY3_TEMPERATURE` | | `0.9` | Hy3-recommended default. |
| `HY3_TOP_P` | | `1.0` | Hy3-recommended default. |
| `HY3_MAX_TOKENS` | | (unset) | Optional response cap. |
| `HY3_TIMEOUT` | | `120` | Request timeout (seconds). |
| `HY3_DATA_DIR` | | (unset) | Restrict file reads to this directory (recommended). |
| `HY3_MAX_FILE_MB` | | `50` | Reject larger files. |
| `HY3_MAX_ROWS` | | `100000` | Truncate larger datasets on load. |

See [`.env.example`](.env.example) for a copy-paste template.

> **Endpoint note:** `HY3_BASE_URL`/`HY3_MODEL` above are the Tencent-hosted
> defaults. Confirm the exact model id available to your account in the Hunyuan
> API console and set `HY3_MODEL` accordingly. If your endpoint rejects the
> `chat_template_kwargs` field, set `HY3_REASONING_EFFORT=` (empty) to omit it.

## Client setup

### Cursor

Add to `~/.cursor/mcp.json` (global) or `.cursor/mcp.json` (project). Full example:
[`configs/cursor.mcp.json`](configs/cursor.mcp.json).

```json
{
  "mcpServers": {
    "hy3-data-analyst": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/Tencent-Hunyuan/Hy3.git@rhinobird2026#subdirectory=mcp", "hy3-data-analyst"],
      "env": {
        "HY3_API_KEY": "REPLACE_WITH_YOUR_HY3_API_KEY",
        "HY3_BASE_URL": "https://tokenhub.tencentmaas.com/v1",
        "HY3_MODEL": "hy3"
      }
    }
  }
}
```

Reload Cursor → the `hy3-data-analyst` tools appear in the MCP panel.

### CodeBuddy / WorkBuddy

**Project-level config:** put [`configs/codebuddy.mcp.json`](configs/codebuddy.mcp.json)
at `.codebuddy/mcp.json` in your project root (or paste its `mcpServers` block into
CodeBuddy's MCP settings). It sets `HY3_DATA_DIR=${workspaceFolder}` so the server
can only read files inside the open project.

**CLI add command** (adjust to your CodeBuddy version):

```bash
codebuddy mcp add hy3-data-analyst \
  --command uvx \
  --arg "--from" \
  --arg "git+https://github.com/Tencent-Hunyuan/Hy3.git@rhinobird2026#subdirectory=mcp" \
  --arg "hy3-data-analyst" \
  --env HY3_API_KEY=$HY3_API_KEY \
  --env HY3_BASE_URL=https://tokenhub.tencentmaas.com/v1 \
  --env HY3_MODEL=hy3
```

**Runnable demo prompt** (works once connected):

> Load `examples/sample_sales.csv`, then analyze the monthly revenue trend and the
> top products by region.

This triggers `load_dataset` → `analyze_data` and returns a grounded write-up.

> The exact CodeBuddy config path and CLI flags can vary by version — verify against
> your installed CodeBuddy's MCP docs; the `mcpServers` JSON schema above is standard.

### Other clients (Cline, Claude Desktop, …)

Any client that speaks MCP over stdio works — use the same `command`, `args`, and
`env`. For Cline, add the `mcpServers` block to its MCP settings JSON.

## Usage examples

Once connected, just talk to your client. Under the hood it calls the tools:

**Load + exact numbers (deterministic, no key):**

```jsonc
load_dataset({ "path": "examples/sample_sales.csv" })
// → { "dataset_id": "sample_sales", "rows": 48, "columns": 9, "column_types": {...}, "sample_rows": [...] }

query_dataset({ "dataset_id": "sample_sales", "group_by": ["region"], "metric": "revenue", "agg": "sum" })
// → { "records": [ {"region": "North", "revenue": ...}, ... ] }
```

**Grounded analysis (Hy3):**

```jsonc
analyze_data({
  "dataset_id": "sample_sales",
  "question": "How is monthly revenue trending, and which product/region drives it?"
})
// → a written analysis citing the computed monthly totals and correlations
```

**Chart recommendation (Hy3):**

```jsonc
describe_chart({ "dataset_id": "sample_sales", "intent": "monthly revenue trend by region" })
// → chart descriptions + a Vega-Lite v5 spec in a ```json block
```

## Verify it works

```bash
cd mcp

# 1) Unit tests for the deterministic layer (no network, no key)
uv run --extra test pytest        # or: pytest

# 2) Inspect the live server & call the no-key tools
npx @modelcontextprotocol/inspector uvx --from . hy3-data-analyst
#   → list tools, call load_dataset / profile_dataset / query_dataset

# 3) End-to-end with a real key
export HY3_API_KEY=YOUR_KEY
#   → in the Inspector, call analyze_data / describe_chart on examples/sample_sales.csv
```

Then load the server in **Cursor** and in **CodeBuddy/WorkBuddy** and run the demo
prompt — see [`docs/demo.md`](docs/demo.md) for the recording script.

## Demo

![demo](docs/demo.gif)

<!-- Record with docs/demo.md and drop demo.gif here. -->

## Security notes

- The Hy3 API key is read from the environment only; nothing is written to disk.
- Only compact **statistics** (not raw rows beyond a small sample) are sent to the
  Hy3 endpoint.
- Set `HY3_DATA_DIR` to sandbox file reads to a single directory.
- `query_dataset` uses whitelisted aggregations/operators — no `eval`/arbitrary code.

## License

Apache-2.0, matching the parent Hy3 repository.
