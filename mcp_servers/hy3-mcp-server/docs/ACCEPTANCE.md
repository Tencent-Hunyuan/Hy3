# Acceptance Checklist

This server is submitted for the Rhino-Bird 2026 issue:

> Build an MCP Server powered by Hy3
> https://github.com/Tencent-Hunyuan/Hy3/issues/3

| Requirement | Status | Evidence |
| --- | --- | --- |
| MCP protocol implementation | Done | TypeScript SDK, stdio transport in `src/index.ts` |
| At least 3 MCP tools | Done | `hy3_search`, `hy3_analyze`, `hy3_research`, `hy3_format_report` |
| Hy3 API integration | Done | OpenAI-compatible client in `src/hy3-client.ts` |
| Additional data source | Done | Optional Tavily web search in `src/tools/search.ts` |
| No hardcoded API keys | Done | All keys read from environment variables |
| Client config examples | Done | `examples/codebuddy.mcp.json`, `examples/cursor.mcp.json`, `examples/cline_mcp_settings.json`, `.mcp.json` |
| One-click install | Done | `npm ci && npm run build && npm start` |
| Automated verification | Done | 8 tests in `tests/`; run with `npm test` |
| Demo video or GIF | In progress | See `docs/DEMO_GUIDE.md` |

## Verification Commands

```bash
npm ci
npm run build
npm test
npm run smoke
```

## Client Configuration

Import one of the files under `examples/` into CodeBuddy, WorkBuddy, Cursor, or Cline, then replace `path/to/hy3-mcp-server` with the absolute path to this directory.