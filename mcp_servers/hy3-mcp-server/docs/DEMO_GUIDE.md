# Demo Recording Guide

The issue asks for a demo video or GIF showing the MCP server being called from a real MCP client.

## Recommended flow

1. Build the server: `npm ci && npm run build`
2. Import a client config from `examples/`:
   - CodeBuddy / WorkBuddy: `examples/codebuddy.mcp.json`
   - Cursor: `examples/cursor.mcp.json`
   - Cline / Roo Code: `examples/cline_mcp_settings.json`
3. Replace `path/to/hy3-mcp-server` with the absolute path and set `HY3_API_KEY`.
4. In the client, ask the agent to run a research task, for example:
   `使用 hy3_research 研究一下腾讯 2026 年 AI 开源项目，并生成 Markdown 报告`
5. Record the screen while the agent discovers tools and calls `hy3_search`, `hy3_analyze`, or `hy3_research`.
6. Save the recording as `docs/assets/demo.gif` or `docs/assets/demo.mp4` and mention it in the PR.

## Scripted fallback

If a GUI recording is not available, run:

```bash
npm run smoke
```

This uses the official MCP TypeScript client to connect over stdio, list all four tools, and complete a `hy3_format_report` call.