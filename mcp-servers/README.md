# MCP Servers for Hy3

This directory contains community MCP (Model Context Protocol) servers that integrate [Tencent Hy3](https://github.com/Tencent-Hunyuan/Hy3) capabilities into AI clients.

## Available Servers

| Server | Scenario | Tools | Language |
|---|---|---|---|
| [hy3-research-assistant](hy3-research-assistant/) | Deep Research Assistant | `search_web`, `read_document`, `deep_analyze`, `synthesize_report`, `research_pipeline` | Python |

## Quick Start

```bash
cd mcp-servers/hy3-research-assistant
./install.sh          # macOS/Linux
# or
.\install.ps1         # Windows
```

See each server's README for MCP client configuration (Cursor, CodeBuddy, Cline, etc.).
