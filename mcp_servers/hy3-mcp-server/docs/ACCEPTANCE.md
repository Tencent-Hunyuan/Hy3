# 验收清单

本服务器用于犀牛鸟 2026 issue：

> Build an MCP Server powered by Hy3
> https://github.com/Tencent-Hunyuan/Hy3/issues/3

| 要求 | 状态 | 对应内容 |
| --- | --- | --- |
| 使用 MCP 协议实现 | 已完成 | TypeScript MCP SDK，stdio 传输，见 `src/index.ts` |
| 至少 3 个 MCP 工具 | 已完成 | `hy3_search`、`hy3_analyze`、`hy3_research`、`hy3_format_report` |
| 调用 Hy3 API 完成核心推理 | 已完成 | OpenAI 兼容客户端，支持 Chat Completions 与 Responses API，见 `src/hy3-client.ts` |
| 额外接入 1~2 个数据源 | 已完成 | 可选 Tavily 搜索，见 `src/tools/search.ts` |
| 不硬编码 API Key | 已完成 | 所有 Key 通过环境变量传入 |
| 提供客户端配置示例 | 已完成 | `examples/codebuddy.mcp.json`、`examples/cursor.mcp.json`、`examples/cline_mcp_settings.json`、`.mcp.json` |
| 一键安装 | 已完成 | `npm ci && npm run build && npm start` |
| 自动化验证 | 已完成 | `tests/` 下 8 个测试，执行 `npm test` |
| 官方 API 接入验证 | 已完成 | `npm run demo:api` 按官方 curl 协议调用 Chat Completions 与 Responses API |
| demo 视频或 GIF | 待补充 | 见 `docs/DEMO_GUIDE.md` |

## 验证命令

```bash
npm ci
npm run build
npm test
npm run smoke
npm run demo:api
```

## 客户端配置

把 `examples/` 下的配置文件导入 CodeBuddy、WorkBuddy、Cursor 或 Cline，并把 `path/to/hy3-mcp-server` 替换成本机绝对路径。