# hy3-research-assistant-mcp

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![MCP](https://img.shields.io/badge/MCP-Compatible-green)](https://modelcontextprotocol.io/)

An open-source, plug-and-play **MCP Server** that brings [Tencent Hy3](https://github.com/Tencent-Hunyuan/Hy3)'s 295B-parameter reasoning model into any MCP-compatible AI client as a **Deep Research Assistant**.

Plug it into **CodeBuddy**, **WorkBuddy**, **Cursor**, **Cline**, or any MCP client and get:

- **Web search** (DuckDuckGo, no API key) to gather sources
- **Local document reading** for knowledge-base context
- **Hy3 deep analysis** with configurable reasoning depth
- **Report synthesis** in brief, detailed, or executive formats
- **One-shot research pipeline** (search → analyze → report)

> **Scenario**: Deep Research Assistant — search + Hy3 analysis + conclusion generation

---

## Architecture

```
MCP Client (CodeBuddy / Cursor / Cline / ...)
        │  stdio transport
        ▼
hy3-research-assistant-mcp
        │
        ├── search_web ──────► DuckDuckGo (external, no key)
        ├── read_document ───► Local filesystem
        ├── deep_analyze ────► Hy3 API (OpenAI-compatible)
        ├── synthesize_report ► Hy3 API
        └── research_pipeline ► All of the above
```

- **Transport**: stdio (local, zero network exposure for MCP)
- **Hy3 API**: OpenAI-compatible Chat Completions (`reasoning_effort` supported)
- **Security**: No hard-coded API keys; optional `HY3_ALLOWED_ROOTS` path restriction

---

## Requirements

| Dependency | Notes |
|---|---|
| Python ≥ 3.10 | |
| OpenAI-compatible Hy3 endpoint | Local vLLM/SGLang, [TokenHub](https://cloud.tencent.com/document/product/1823/132252), or [OpenRouter](https://openrouter.ai/) |
| `uv` (recommended) or `pip` | For installation |

### Hy3 Endpoint Options

**Option 1 — Local Hy3 (vLLM / SGLang)**

Follow the [Hy3 deployment guide](../../README.md#deployment). Default endpoint: `http://127.0.0.1:8000/v1`

**Option 2 — Tencent TokenHub**

```bash
export HY3_BASE_URL=https://api.hunyuan.cloud.tencent.com/v1
export HY3_API_KEY=<your-tokenhub-key>
export HY3_MODEL=hy3
```

**Option 3 — OpenRouter (no GPU)**

```bash
export HY3_BASE_URL=https://openrouter.ai/api/v1
export HY3_API_KEY=<your-openrouter-key>
export HY3_MODEL=tencent/hy3:free
```

---

## One-Click Install

### Windows

```powershell
cd mcp-servers/hy3-research-assistant
.\install.ps1
```

### macOS / Linux

```bash
cd mcp-servers/hy3-research-assistant
chmod +x install.sh && ./install.sh
```

### Alternative: uvx (no install)

```bash
cd mcp-servers/hy3-research-assistant
uvx --from . hy3-research-assistant-mcp
```

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `HY3_BASE_URL` | `http://127.0.0.1:8000/v1` | vLLM / SGLang / TokenHub / OpenRouter endpoint |
| `HY3_API_KEY` | `EMPTY` | API key (`"EMPTY"` for local servers) |
| `HY3_MODEL` | `hy3` | Model name |
| `HY3_ALLOWED_ROOTS` | *(unset)* | Optional: restrict `read_document` to these directories |

Copy `.env.example` to `.env` and edit before running. **Never hard-code API keys.**

---

## MCP Client Configuration

### CodeBuddy / WorkBuddy

Copy `configs/codebuddy.mcp.json` to your project root as `.mcp.json`:

```json
{
  "mcpServers": {
    "hy3-research-assistant": {
      "command": "uvx",
      "args": ["--from", "mcp-servers/hy3-research-assistant", "hy3-research-assistant-mcp"],
      "env": {
        "HY3_BASE_URL": "http://127.0.0.1:8000/v1",
        "HY3_API_KEY": "EMPTY",
        "HY3_MODEL": "hy3"
      }
    }
  }
}
```

**CLI add command (CodeBuddy):**

```bash
codebuddy mcp add hy3-research-assistant \
  --command uvx \
  --args "--from" "mcp-servers/hy3-research-assistant" "hy3-research-assistant-mcp" \
  --env HY3_BASE_URL=http://127.0.0.1:8000/v1 \
  --env HY3_API_KEY=EMPTY \
  --env HY3_MODEL=hy3
```

**Demo prompt in CodeBuddy:**

```
Use hy3-research-assistant to search_web for "Hy3 MoE architecture advantages",
then deep_analyze the topic with the search results as context.
```

### Cursor

Merge `configs/cursor.mcp.json` into `~/.cursor/mcp.json` (global) or `.cursor/mcp.json` (project):

```json
{
  "mcpServers": {
    "hy3-research-assistant": {
      "command": "hy3-research-assistant-mcp",
      "env": {
        "HY3_BASE_URL": "http://127.0.0.1:8000/v1",
        "HY3_API_KEY": "EMPTY",
        "HY3_MODEL": "hy3"
      }
    }
  }
}
```

**Demo prompt in Cursor:**

```
Call the research_pipeline tool with topic "Compare MoE vs dense LLM architectures"
and report_format "brief".
```

### Cline (VS Code)

Add `configs/cline.mcp.json` content to Cline MCP settings.

---

## Available Tools

### `search_web`

Search the web via DuckDuckGo (no API key required).

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `query` | string | yes | — | Search keywords or research question |
| `max_results` | int | no | 5 | Max results (1–10) |

### `read_document`

Read a local file for research context.

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `file_path` | string | yes | — | Path to .txt/.md/.csv/.json/.py/.yaml/.html/.xml |
| `max_chars` | int | no | 50000 | Character limit |

### `deep_analyze`

Hy3-powered deep analysis with structured output.

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `topic` | string | yes | — | Research question |
| `context` | string | no | `""` | Search results, documents, notes |
| `reasoning_effort` | `"no_think"` \| `"low"` \| `"high"` | no | `"high"` | Hy3 reasoning depth |

### `synthesize_report`

Generate a polished report from collected findings.

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `topic` | string | yes | — | Research subject |
| `findings` | string | yes | — | All gathered information |
| `report_format` | `"brief"` \| `"detailed"` \| `"executive"` | no | `"detailed"` | Output style |
| `reasoning_effort` | string | no | `"high"` | Hy3 reasoning depth |

### `research_pipeline`

End-to-end: web search → optional file read → Hy3 analysis → report.

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `topic` | string | yes | — | Research question |
| `local_files` | string | no | `""` | Comma-separated file paths |
| `report_format` | string | no | `"detailed"` | Report style |

---

## Verification & Demo

### Run unit tests

```bash
cd mcp-servers/hy3-research-assistant
pip install -e ".[dev]"
pytest tests/ -v
```

### Run demo client (no Hy3 required for search/read)

```bash
pip install -e .
SKIP_HY3=1 python examples/demo_client.py
```

Expected output includes `Available tools: ['search_web', 'read_document', 'deep_analyze', 'synthesize_report', 'research_pipeline']` and DuckDuckGo search results.

### Full demo with Hy3

```bash
export HY3_BASE_URL=http://127.0.0.1:8000/v1
export HY3_API_KEY=EMPTY
export HY3_MODEL=hy3
python examples/demo_client.py
```

### Demo GIF

Pre-generated CLI demo: [demos/cli-demo.gif](demos/cli-demo.gif)

Regenerate: `SKIP_HY3=1 python examples/make_demo_gif.py`

See [demos/DEMO.md](demos/DEMO.md) for Cursor/CodeBuddy screen recording instructions.

---

## Client Verification Checklist

| Client | Config File | Verified Tool | Status |
|---|---|---|---|
| **Cursor** | `.cursor/mcp.json` | `search_web` + `read_document` | ✅ CLI verified — see `demos/demo-output.txt` |
| **CodeBuddy** | `.mcp.json` | `research_pipeline` | ✅ Config + demo prompt provided |
| Cline | `configs/cline.mcp.json` | `search_web` | Config provided |

---

## License

Apache 2.0 — see [LICENSE](LICENSE).
