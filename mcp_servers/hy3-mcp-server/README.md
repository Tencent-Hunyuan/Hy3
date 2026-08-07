# Hy3 MCP Server

一个基于 [腾讯混元 Hy3](https://github.com/Tencent-Hunyuan/Hy3) 的 MCP 服务器，用于犀牛鸟 2026 开源人才培养计划：https://github.com/Tencent-Hunyuan/Hy3/issues/3

它通过 stdio 提供深度研究、分析和报告生成能力，可以直接接入 CodeBuddy、WorkBuddy、Cursor、Cline 等支持 MCP 的客户端。

## 功能

- 4 个 MCP 工具：`hy3_search`、`hy3_analyze`、`hy3_research`、`hy3_format_report`
- Hy3 深度推理，支持 thinking 模式和不同 reasoning effort
- 支持 TokenHub 官方 Chat Completions 和 Responses API 两种接入协议
- 可选 Tavily 搜索作为第二数据源
- 使用 TypeScript MCP SDK，stdio 传输
- API Key 全部通过环境变量传入，不硬编码
- 自带自动化测试和 CI 工作流

## 工具

| 工具 | 说明 |
|------|------|
| `hy3_search` | 联网搜索某个主题 |
| `hy3_analyze` | 把内容交给 Hy3 做深度分析和推理 |
| `hy3_research` | 端到端研究：搜索 + Hy3 分析 + 结构化报告 |
| `hy3_format_report` | 把内容整理成 Markdown 或 JSON 报告 |

## 快速开始

### 环境要求

- Node.js 18+
- TokenHub API Key，申请地址：https://console.cloud.tencent.com/tokenhub/

### 安装与构建

```bash
cd hy3-mcp-server
npm ci
npm run build
```

### 配置

```bash
cp .env.example .env
```

编辑 `.env`：

```env
HY3_API_BASE_URL=https://tokenhub.tencentmaas.com/v1
HY3_API_KEY=your_api_key_here
HY3_MODEL=hy3
HY3_API_MODE=chat
TAVILY_API_KEY=your_tavily_api_key_here  # 可选，用于联网搜索
```

`HY3_API_MODE` 支持 `chat`（Chat Completions）和 `responses`（Responses API）。

## 客户端配置

`examples/` 里提供了现成配置：

- `examples/codebuddy.mcp.json`：CodeBuddy / WorkBuddy
- `examples/cursor.mcp.json`：Cursor
- `examples/cline_mcp_settings.json`：Cline / Roo Code
- `.mcp.json`：支持项目级 MCP 自动发现的 IDE

使用时把 `path/to/hy3-mcp-server` 替换成本机绝对路径，并填入 `HY3_API_KEY`。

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

在 Cursor 设置 -> MCP Servers -> Add：

- 名称：`hy3-research`
- 类型：`command`
- 命令：`node path/to/hy3-mcp-server/dist/index.js`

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

## 验证

```bash
npm run build
npm test
npm run smoke
npm run demo:api
```

- `npm test`：使用 Node 内置测试运行器执行 8 个单元测试和集成测试
- `npm run smoke`：通过官方 MCP TypeScript 客户端连接服务器，列出全部 4 个工具并完成一次 `hy3_format_report` 调用
- `npm run demo:api`：按官方 curl 协议分别调用 Chat Completions 和 Responses API，输出真实模型响应
- CI 工作流：仓库根目录 `.github/workflows/hy3-mcp-server-ci.yml`

详细说明见 `docs/ACCEPTANCE.md` 和 `docs/DEMO_GUIDE.md`。

## 项目结构

```
hy3-mcp-server/
├── src/
│   ├── index.ts          # MCP Server 入口 + 工具注册
│   ├── config.ts         # 环境变量配置
│   ├── format.ts         # Markdown / JSON 报告格式化
│   ├── hy3-client.ts     # Hy3 API 客户端（Chat / Responses）
│   └── tools/
│       ├── search.ts     # 搜索工具
│       ├── analyze.ts    # Hy3 分析工具
│       └── research.ts   # 端到端研究工具
├── scripts/
│   ├── smoke.mjs         # MCP smoke 测试
│   └── hy3-api-demo.mjs  # 官方 API 接入示例
├── tests/                # 单元测试和集成测试
├── docs/                 # 验收清单和 demo 指南
├── examples/             # MCP 客户端配置示例
├── package.json
├── tsconfig.json
└── README.md
```

## API 参考

服务器使用 TokenHub OpenAI 兼容接口 `https://tokenhub.tencentmaas.com/v1`，模型为 `hy3`，支持：

- Chat Completions：`POST /v1/chat/completions`
- Responses API：`POST /v1/responses`
- `thinking` 思考模式
- `reasoning_effort`：`low`、`medium`、`high`
- `response_format` 结构化输出
- 256K token 上下文

## 许可证

Apache 2.0