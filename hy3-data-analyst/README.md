# hy3-data-analyst

A Python MCP (Model Context Protocol) Server for local data file analysis: explore, summarize, visualize, and AI-powered Q&A. Built with FastMCP, pandas, matplotlib, and Hy3.

## Features

- **4 MCP Tools**: `list_data_files`, `stats_summary`, `plot_chart`, `ask_data`
- **Multi-format support**: CSV, JSON, Excel (.xlsx/.xls)
- **AI-powered Q&A**: Integrates with Hy3 for intelligent data analysis
- **Offline mode**: Listing, stats, and plotting work without an API key
- **Cross-platform**: Windows, Linux, macOS

## Requirements

- Python 3.10+
- See [requirements.txt](requirements.txt) for dependencies

## Installation

```bash
cd hy3-data-analyst
pip install -e .
```

## Configuration

### Environment Variables

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

| Variable | Required | Default | Description |
|----------|:---:|---|---|
| `HY3_API_KEY` | Y* | — | Your Hy3 API key |
| `HY3_API_BASE_URL` | N | `https://tokenhub-intl.tencentmaas.com/v1` | API endpoint |
| `HY3_MODEL_NAME` | N | `hy3` | Model name |
| `HY3_MCP_ROOT` | N | CWD | Workspace root for file access |

\* `HY3_API_KEY` is only required for `ask_data`. Other tools work without it.

### Start the Server

```bash
python -m hy3_data_analyst.server
```

## MCP Client Configuration

### CodeBuddy

```json
{
  "mcpServers": {
    "hy3-data-analyst": {
      "command": "/path/to/your/python",
      "args": ["-m", "hy3_data_analyst.server"],
      "env": {
        "HY3_ENV_FILE": "/path/to/hy3-data-analyst/.env"
      }
    }
  }
}
```

### Trae

```json
{
  "mcpServers": {
    "hy3-data-analyst": {
      "command": "/path/to/your/python",
      "args": ["-m", "hy3_data_analyst.server"],
      "env": {
        "HY3_ENV_FILE": "/path/to/hy3-data-analyst/.env"
      }
    }
  }
}
```

Pre-made config templates are also available in [shared/](../shared/).

## Tools

| Tool | Description |
|------|-------------|
| `list_data_files` | List CSV/JSON/Excel files under a directory |
| `stats_summary` | Generate statistical summary (shape, missing values, numeric stats, top categories) |
| `plot_chart` | Draw line/bar/scatter/histogram charts and save as PNG |
| `ask_data` | Ask natural language questions about the data (requires Hy3 API key) |

## Typical Workflow

1. **List files**: "What data files do I have?" → `list_data_files`
2. **Get statistics**: "Show me a summary of sales.csv" → `stats_summary`
3. **Plot chart**: "Plot a bar chart of sales by region" → `plot_chart`
4. **Ask questions**: "Which region had the highest revenue?" → `ask_data`

## Protocol Verification

Test the MCP JSON-RPC protocol without an API key:

```bash
python stdio_client.py
```

## Project Structure

```
hy3-data-analyst/
├── src/hy3_data_analyst/
│   ├── server.py          # Main entry point
│   ├── config.py          # Env var loading & validation
│   ├── data_utils.py      # Safe file I/O
│   ├── stats.py           # Statistical summary
│   ├── plot.py            # Chart plotting
│   ├── hy3_client.py      # Hy3 API client
│   └── tools.py           # MCP tool registration
├── tests/                 # pytest test suite
├── examples/              # Sample data & MCP configs
├── requirements.txt       # Python dependencies
├── pyproject.toml         # Package metadata
├── stdio_client.py        # Protocol test client
└── .env.example           # Environment variable template
```

## License

MIT
