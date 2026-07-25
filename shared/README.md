# Hy3 MCP Projects

基于腾讯混元大模型（Hy3）构建的 MCP（Model Context Protocol）Server 集合，使 AI 客户端（如 CodeBuddy、Trae）能够通过标准协议调用 Hy3 完成数据分析和多 Agent 协同任务。

> 本项目为 **犀牛鸟 2026（RhinoBird 2026）** 活动开发，已向 [Tencent-Hunyuan/Hy3](https://github.com/Tencent-Hunyuan/Hy3) 仓库的 `rhinobird2026` 分支提交 PR。

## 项目概览

| 项目 | 说明 | 技术栈 |
|------|------|--------|
| [hy3-data-analyst](../hy3-data-analyst/) | 数据分析 MCP Server：数据预览、统计摘要、可视化图表、AI 智能问答 | FastMCP + pandas + matplotlib |
| [hy3-agent-orchestrator](../hy3-agent-orchestrator/) | 多 Agent 协同 MCP Server：任务分解、角色分配、进度监控、结果合成 | FastMCP + Hy3 API |

### 工具一览

**hy3-data-analyst（4 个工具）**

| 工具 | 功能 |
|------|------|
| `list_data_files` | 列出目录下的 CSV/JSON/Excel 数据文件 |
| `stats_summary` | 生成统计摘要（行数、缺失值、数值统计、分类频数） |
| `plot_chart` | 绘制折线/柱状/散点/直方图并保存为 PNG |
| `ask_data` | 基于数据内容进行 AI 自然语言问答 |

**hy3-agent-orchestrator（4 个工具）**

| 工具 | 功能 |
|------|------|
| `decompose_task` | 将复杂任务拆解为 3-5 个可并行执行的子任务 |
| `assign_team` | 为每个子任务分配 Agent 角色及模型参数 |
| `monitor_progress` | 监控子任务执行状态与进度 |
| `synthesize_results` | 将多个子任务结果合成为一份综合报告 |

## 客户端兼容性验证

已在以下 MCP 客户端上完成测试：

| 客户端 | hy3-data-analyst | hy3-agent-orchestrator | 备注 |
|--------|:---:|:---:|------|
| **CodeBuddy** | 4/4 工具通过 | 4/4 工具通过 | 全功能支持 |
| **Trae** | 4/4 工具通过 | 4/4 工具通过 | 全功能支持 |

### 演示视频

`shared/demo/` 目录包含以下演示视频，展示在 CodeBuddy 和 Trae 中调用两个 MCP Server 的完整流程：

| 视频文件 | 内容 |
|----------|------|
| `data_analyst_codebuddy.mp4` | 在 CodeBuddy 中调用 hy3-data-analyst 的 4 个工具 |
| `data_analyst_Trae.mp4` | 在 Trae 中调用 hy3-data-analyst 的 4 个工具 |
| `orchestrator_codebuddy.mp4` | 在 CodeBuddy 中调用 hy3-agent-orchestrator 的 4 个工具 |
| `orchestrator_trae.mp4` | 在 Trae 中调用 hy3-agent-orchestrator 的 4 个工具 |

## 快速开始

### 1. 安装依赖

```bash
# 安装 hy3-data-analyst
cd hy3-data-analyst
pip install -e .

# 安装 hy3-agent-orchestrator
cd ../hy3-agent-orchestrator
pip install -e .
```

### 2. 配置环境变量

两个项目均支持通过 `.env` 文件配置。复制模板并填入实际值：

```bash
cp shared/.env.example hy3-data-analyst/.env
cp shared/.env.example hy3-agent-orchestrator/.env
```

编辑 `.env` 文件：

```
HY3_API_KEY=sk-your-actual-key
HY3_API_BASE_URL=https://tokenhub-intl.tencentmaas.com/v1
HY3_MODEL_NAME=hy3
MOCK_MODE=false
```

> **无 API Key 测试**：`hy3-agent-orchestrator` 支持 `MOCK_MODE=true`，可在无 API Key 的情况下进行完整的功能测试。

| 环境变量 | 必填 | 默认值 | 说明 |
|----------|:---:|---|---|
| `HY3_API_KEY` | Y* | — | Hy3 API 密钥 |
| `HY3_API_BASE_URL` | N | `https://tokenhub-intl.tencentmaas.com/v1` | API 端点 |
| `HY3_MODEL_NAME` | N | `hy3` | 模型名称 |
| `MOCK_MODE` | N | `false` | 设为 `true` 可无 Key 测试（仅 orchestrator） |
| `HY3_MCP_ROOT` | N | CWD | 数据文件工作区根目录（仅 analyst） |

### 3. 配置 MCP 客户端

#### CodeBuddy

将以下内容添加到 CodeBuddy 的 MCP 设置中（替换 `/path/to/...` 为你的实际路径）：

```json
{
  "mcpServers": {
    "hy3-data-analyst": {
      "command": "/path/to/your/python",
      "args": ["-m", "hy3_data_analyst.server"],
      "env": {
        "HY3_ENV_FILE": "/path/to/hy3-data-analyst/.env"
      }
    },
    "hy3-agent-orchestrator": {
      "command": "/path/to/your/python",
      "args": ["-m", "hy3_agent_orchestrator.server"],
      "env": {
        "HY3_ENV_FILE": "/path/to/hy3-agent-orchestrator/.env",
        "MOCK_MODE": "true"
      }
    }
  }
}
```

#### Trae

Trae 的配置格式与 CodeBuddy 相同，将上述内容添加到 Trae 的 MCP 配置文件即可。

> 配置文件模板：[mcp.codebuddy.json](mcp.codebuddy.json) / [mcp.trae.json](mcp.trae.json)

### 4. 验证

启动后，在 AI 客户端对话中输入"list available tools"，应能看到对应项目的 4 个工具。

命令行协议验证（无需客户端）：

```bash
# 测试数据分析 Server
cd hy3-data-analyst
python stdio_client.py

# 测试编排 Server（Mock 模式）
cd ../hy3-agent-orchestrator
MOCK_MODE=true python stdio_client.py
```

## 项目结构

```
MCP_hy3/
├── shared/                        # 共享资源
│   ├── README.md                  # 本文件：项目总览
│   ├── .env.example               # 环境变量模板
│   ├── mcp.codebuddy.json        # CodeBuddy 配置模板
│   ├── mcp.trae.json             # Trae 配置模板
│   └── demo/                      # 演示视频
├── hy3-data-analyst/              # 数据分析 MCP Server
│   ├── src/hy3_data_analyst/
│   │   ├── server.py              # 主入口
│   │   ├── config.py              # 环境变量管理
│   │   ├── hy3_client.py          # Hy3 API 客户端
│   │   ├── tools.py               # MCP 工具注册
│   │   ├── data_utils.py          # 安全文件 I/O
│   │   ├── stats.py               # 统计摘要
│   │   └── plot.py                # 图表绘制
│   ├── tests/                     # 单元测试
│   ├── examples/                  # 示例数据
│   └── ...
└── hy3-agent-orchestrator/        # Agent 编排 MCP Server
    ├── src/hy3_agent_orchestrator/
    │   ├── server.py              # 主入口
    │   ├── config.py              # 环境变量管理
    │   ├── hy3_client.py          # Hy3 API 客户端（含 Mock）
    │   └── tools.py               # MCP 工具注册
    └── ...
```

## 技术实现

- **MCP 协议**：基于 `mcp` Python SDK（FastMCP），通过 stdio 传输实现 JSON-RPC 通信
- **AI 后端**：通过 OpenAI 兼容接口调用 Hy3 大模型
- **Mock 模式**：`hy3-agent-orchestrator` 的 `hy3_client.py` 内置关键词检测路由，无 API 时返回预设响应
- **数据可视化**：`hy3-data-analyst` 使用 matplotlib + seaborn 生成 PNG 图表

## License

MIT
