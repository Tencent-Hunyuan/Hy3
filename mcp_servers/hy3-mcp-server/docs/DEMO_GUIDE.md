# Demo 录制指南

issue 要求提供一段 demo 视频或 GIF，展示服务器在真实 MCP 客户端中被调用。

## 推荐流程

1. 构建服务器：`npm ci && npm run build`
2. 从 `examples/` 导入客户端配置：
   - CodeBuddy / WorkBuddy：`examples/codebuddy.mcp.json`
   - Cursor：`examples/cursor.mcp.json`
   - Cline / Roo Code：`examples/cline_mcp_settings.json`
3. 把 `path/to/hy3-mcp-server` 替换成绝对路径，并配置 `HY3_API_KEY`
4. 先用真实 API 确认接入：`npm run demo:api`
5. 在客户端里让 Agent 执行研究任务，例如：
   `使用 hy3_research 研究一下腾讯 2026 年 AI 开源项目，并生成 Markdown 报告`
6. 录屏展示客户端发现工具并调用 `hy3_search`、`hy3_analyze` 或 `hy3_research`
7. 保存为 `docs/assets/demo.gif` 或 `docs/assets/demo.mp4`，并在 PR 里说明

## 无 GUI 时的替代验证

如果没有条件录屏，至少运行：

```bash
npm run smoke
npm run demo:api
```

`npm run smoke` 使用官方 MCP TypeScript 客户端通过 stdio 连接服务器，列出全部 4 个工具，并完成一次 `hy3_format_report` 调用。`npm run demo:api` 直接调用 TokenHub 的 Chat Completions 和 Responses API，证明 Hy3 接入代码真实可用。