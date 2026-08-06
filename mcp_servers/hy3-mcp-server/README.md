# Hy3 MCP Server

A Model Context Protocol (MCP) server powered by [Tencent Hunyuan Hy3](https://github.com/Tencent-Hunyuan/Hy3) — a 295B MoE reasoning model. Provides deep research, analysis, and content generation tools for any MCP-compatible client (CodeBuddy, WorkBuddy, Cursor, Cline, etc.).

## Features

- **4 MCP tools**: search, analyze, research, format report
- **Hy3 reasoning engine**: leverages Hy3's 256K context and thinking mode for deep analysis
- **Web search integration**: optional Tavily API for up-to-date information
- **Stdio transport**: works with any MCP client locally
- **One-click setup**: `npm install && npm run build`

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

### Installation

```bash
# Clone or enter the project directory
cd hy3-mcp-server

# Install dependencies
npm install

# Build TypeScript
npm run build

# Configure environment
cp .env.example .env
# Edit .env and set your HY3_API_KEY
```

### Configuration

Edit `.env`:

```env
HY3_API_BASE_URL=https://wcode.net/api/gpt/v1
HY3_API_KEY=your_api_key_here
HY3_MODEL=tencent/hy3
TAVILY_API_KEY=your_tavily_api_key_here  # Optional, for web search
```

### Usage with MCP Clients

#### CodeBuddy / WorkBuddy

Add to your project-level MCP config:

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

#### Cursor

In Cursor settings → MCP Servers → Add:

- Name: `hy3-research`
- Type: `command`
- Command: `node path/to/hy3-mcp-server/dist/index.js`

#### Cline / Roo Code

Configure in MCP settings file:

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

### Testing

```bash
# Run directly to verify
node dist/index.js

# Or with tsx for development
npx tsx src/index.ts
```

## Project Structure

```
hy3-mcp-server/
├── src/
│   ├── index.ts          # MCP Server entry + tool registration
│   ├── config.ts         # Environment configuration
│   ├── hy3-client.ts     # Hy3 API client (OpenAI-compatible)
│   ├── tools/
│   │   ├── search.ts     # Web search tool
│   │   ├── analyze.ts    # Hy3 analysis tool
│   │   └── research.ts   # End-to-end research tool
├── dist/                 # Compiled JavaScript
├── .env                  # Environment variables
├── package.json
├── tsconfig.json
└── README.md
```

## API Reference

### Hy3 API

This server uses the OpenAI-compatible API at `https://wcode.net/api/gpt/v1` with model `tencent/hy3`. It supports:

- **Thinking mode**: controlled via `thinking` parameter
- **Reasoning effort**: `low`, `medium`, `high`
- **Structured output**: via `response_format` with `json_schema`
- **Context length**: 256K tokens

## License

Apache 2.0

### Smoke Test

```bash
npm run build
npm run smoke
```

Expected output:

```text
connected; tools: hy3_search, hy3_analyze, hy3_research, hy3_format_report
call result: # Smoke Report
```

### Client Config Examples

Ready-to-use JSON files are available under `examples/`:

- `examples/codebuddy.mcp.json`
- `examples/cursor.mcp.json`
- `examples/cline_mcp_settings.json`
- `.mcp.json` for auto-discovery in MCP-compatible IDEs

Replace the placeholder API key and the `path/to/hy3-mcp-server` path with your local absolute path before importing into the client.