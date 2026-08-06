# Hy3 MCP Server

A Model Context Protocol (MCP) server powered by [Tencent Hunyuan Hy3](https://github.com/Tencent-Hunyuan/Hy3), built for the Rhino-Bird 2026 issue [Build an MCP Server powered by Hy3](https://github.com/Tencent-Hunyuan/Hy3/issues/3).

It provides deep research, analysis, and content generation tools over stdio, so it can be plugged into CodeBuddy, WorkBuddy, Cursor, Cline, and other MCP-compatible clients.

## Features

- 4 MCP tools: `hy3_search`, `hy3_analyze`, `hy3_research`, `hy3_format_report`
- Hy3 reasoning engine with configurable thinking mode and reasoning effort
- Optional Tavily web search as a second data source
- TypeScript MCP SDK with stdio transport
- No hardcoded API keys; all credentials come from environment variables
- Automated tests and CI-ready workflow

## Tools

| Tool | Description |
|------|-------------|
| `hy3_search` | Search the web for information on a topic |
| `hy3_analyze` | Send content to Hy3 for deep reasoning and analysis |
| `hy3_research` | End-to-end research: search + Hy3 analysis + structured report |
| `hy3_format_report` | Format content into markdown or JSON reports |

## Quick Start

### Prerequisites

- Node.js 18+
- Hy3 API key from https://platform.wcode.net

### Install and Build

```bash
cd hy3-mcp-server
npm ci
npm run build
```

### Configure

```bash
cp .env.example .env
```

Edit `.env`:

```env
HY3_API_BASE_URL=https://wcode.net/api/gpt/v1
HY3_API_KEY=your_api_key_here
HY3_MODEL=tencent/hy3
TAVILY_API_KEY=your_tavily_api_key_here  # Optional, for web search
```

## Client Configuration

Ready-to-use files are in `examples/`:

- `examples/codebuddy.mcp.json` for CodeBuddy / WorkBuddy
- `examples/cursor.mcp.json` for Cursor
- `examples/cline_mcp_settings.json` for Cline / Roo Code
- `.mcp.json` for MCP-compatible IDEs with project-level discovery

Replace `path/to/hy3-mcp-server` with the absolute path to this directory and set `HY3_API_KEY`.

### CodeBuddy / WorkBuddy

```json
{
  "mcpServers": {
    "hy3-research": {
      "command": "node",
      "args": ["path/to/hy3-mcp-server/dist/index.js"],
      "env": {
        "HY3_API_KEY": "your-api-key",
        "TAVILY_API_KEY": "your-tavily-key"
      }
    }
  }
}
```

### Cursor

In Cursor settings -> MCP Servers -> Add:

- Name: `hy3-research`
- Type: `command`
- Command: `node path/to/hy3-mcp-server/dist/index.js`

### Cline / Roo Code

```json
{
  "mcpServers": {
    "hy3-research": {
      "command": "node",
      "args": ["path/to/hy3-mcp-server/dist/index.js"],
      "env": {
        "HY3_API_KEY": "your-api-key"
      }
    }
  }
}
```

## Verification

```bash
npm run build
npm test
npm run smoke
```

- `npm test` runs 8 unit and integration tests with the Node test runner.
- `npm run smoke` connects through the official MCP TypeScript client, lists all four tools, and completes a `hy3_format_report` call.
- CI workflow: `.github/workflows/hy3-mcp-server-ci.yml` at the repository root.

See `docs/ACCEPTANCE.md` for the issue requirement checklist and `docs/DEMO_GUIDE.md` for recording a client demo.

## Project Structure

```
hy3-mcp-server/
├── src/
│   ├── index.ts          # MCP Server entry + tool registration
│   ├── config.ts         # Environment configuration
│   ├── format.ts         # Markdown / JSON report formatting
│   ├── hy3-client.ts     # Hy3 API client (OpenAI-compatible)
│   └── tools/
│       ├── search.ts     # Web search tool
│       ├── analyze.ts    # Hy3 analysis tool
│       └── research.ts   # End-to-end research tool
├── tests/                # Unit and integration tests
├── docs/                 # Acceptance checklist and demo guide
├── examples/             # MCP client configuration examples
├── package.json
├── tsconfig.json
└── README.md
```

## API Reference

This server uses the OpenAI-compatible API at `https://wcode.net/api/gpt/v1` with model `tencent/hy3`. It supports:

- Thinking mode via `thinking`
- Reasoning effort: `low`, `medium`, `high`
- Structured output via `response_format`
- 256K token context

## License

Apache 2.0