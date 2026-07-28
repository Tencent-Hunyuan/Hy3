# hy3-research-mcp

中文文档 | [English](./README.md)

基于 **[Hy3](https://github.com/Tencent-Hunyuan/Hy3)**（腾讯混元 295B MoE 推理与智能体模型）的 MCP（Model Context Protocol）Server。任何支持 MCP 的客户端（CodeBuddy / WorkBuddy / Cursor / Cline 等）即插即用，无需额外开发即可获得由 Hy3 驱动的深度研究、文档问答与代码评审能力。

> 本项目对应 [Tencent-Hunyuan/Hy3 issue #3](https://github.com/Tencent-Hunyuan/Hy3/issues/3)（2026 犀牛鸟开源人才培养活动）。

## 功能（4 个工具）

| 工具 | 功能 | Hy3 推理档位 |
|------|------|--------------|
| `web_search` | 纯联网检索（Tavily / 博查），返回标题/URL/摘要 JSON | —（不经过模型） |
| `deep_research` | 联网搜索 → Hy3 分析资料 → 带 `[n]` 引用的 Markdown 研究报告 | `high` / `low` |
| `analyze_document` | 解析本地文件（txt/md/json/csv/diff/代码/pdf）→ 基于原文问答 | 可配置 |
| `review_code` | 逐 hunk 评审 git diff → 按严重级别分组的评审意见与修复建议 | `high` |

外部数据源：**搜索 API**（Tavily 或博查）+ **本地文件读取**，恰好满足 issue 中"额外接入 1~2 个数据源"的要求。核心推理全部通过 Hy3 的 OpenAI 兼容 API 完成（`reasoning_effort`：`no_think` / `low` / `high`）。

## 架构

```
MCP 客户端（CodeBuddy / WorkBuddy / Cursor / Cline）
        │  JSON-RPC over stdio
        ▼
hy3-research-mcp（Python，FastMCP）
   ├─ web_search ──────────► Tavily / 博查 API
   ├─ deep_research ───┐
   ├─ analyze_document ├───► Hy3Client ──► Hy3 OpenAI 兼容 API
   └─ review_code ─────┘        （vLLM / SGLang，HY3_BASE_URL）
```

## 前置条件

1. **Python ≥ 3.10**，建议安装 [uv](https://docs.astral.sh/uv/)。
2. **一个可用的 Hy3 OpenAI 兼容端点**，二选一：
   - 本地 [vLLM](https://github.com/Tencent-Hunyuan/Hy3#vllm) / [SGLang](https://github.com/Tencent-Hunyuan/Hy3#sglang) 部署（见 Hy3 README）；
   - 任何以 OpenAI 兼容 `/v1` 协议提供 Hy3 的托管端点。
3. *（可选，搜索类工具需要）* [Tavily](https://tavily.com) 或[博查](https://open.bochaai.com)的免费 API Key。

## 安装

### 方式 A — uvx 一键运行（推荐，无需安装步骤）

```bash
uvx --from "git+https://github.com/TPJHtpjh/Hy3-MCP.git@rhinobird2026#subdirectory=mcp-server/hy3-research-mcp" hy3-research-mcp
```

### 方式 B — 本地克隆安装

```bash
git clone -b rhinobird2026 https://github.com/TPJHtpjh/Hy3-MCP.git
cd Hy3-MCP/mcp-server/hy3-research-mcp
pip install .            # 或 uv pip install .
# 需要 PDF 支持时：pip install ".[pdf]"
hy3-research-mcp         # 以 stdio 模式启动
```

### 方式 C — 安装脚本

```bash
./install.sh                    # Linux / macOS
powershell -File install.ps1    # Windows
```

## 配置（全部走环境变量，代码零硬编码）

| 变量 | 必填 | 默认值 | 说明 |
|------|------|--------|------|
| `HY3_BASE_URL` | **是** | — | OpenAI 兼容端点，如 `http://127.0.0.1:8000/v1` |
| `HY3_API_KEY` | 否 | `EMPTY` | 本地 vLLM/SGLang 任意值即可 |
| `HY3_MODEL` | 否 | `hy3` | served-model-name |
| `HY3_TEMPERATURE` | 否 | `0.9` | 官方推荐采样温度 |
| `HY3_TOP_P` | 否 | `1.0` | 官方推荐 top_p |
| `HY3_TIMEOUT` | 否 | `300` | 单次请求超时（秒） |
| `SEARCH_PROVIDER` | 否 | `tavily` | `tavily` 或 `bocha` |
| `SEARCH_API_KEY` | 搜索工具需要 | — | 搜索 API Key |

参考 [.env.example](./.env.example)。

## 客户端接入

### CodeBuddy / WorkBuddy（项目级配置）

将 [examples/codebuddy.mcp.json](./examples/codebuddy.mcp.json) 复制为项目根目录的 `.mcp.json`（WorkBuddy 也可合并进 `~/.workbuddy/mcp.json`），或使用 CLI 添加：

```bash
codebuddy mcp add hy3-research \
  -e HY3_BASE_URL=http://127.0.0.1:8000/v1 \
  -e HY3_API_KEY=EMPTY \
  -e SEARCH_API_KEY=tvly-xxx \
  -- uvx --from "git+https://github.com/TPJHtpjh/Hy3-MCP.git@rhinobird2026#subdirectory=mcp-server/hy3-research-mcp" hy3-research-mcp
```

**可直接运行的 demo 提示词：**

> 用 hy3-research 的 `deep_research` 工具研究"MoE 模型的推理成本优化"，输出带引用的结论。

> 用 `review_code` 评审 `examples/sample.diff`，focus 设为 security。

> 用 `analyze_document` 基于 `examples/sample.md` 回答"Hy3 每个 token 激活多少个专家？"

### Cursor

将 [examples/cursor.mcp.json](./examples/cursor.mcp.json) 复制到项目的 `.cursor/mcp.json`（或全局 `~/.cursor/mcp.json`），在 Cursor 设置 → MCP 中启用。

### Cline

将 [examples/cline_settings.json](./examples/cline_settings.json) 合并进 Cline 的 `cline_mcp_settings.json`（Cline → MCP Servers → Configure 打开）。

## 不依赖客户端的快速验证

```bash
# MCP Inspector（需 Node.js）：
npx @modelcontextprotocol/inspector \
  -e HY3_BASE_URL=http://127.0.0.1:8000/v1 \
  uvx --from "git+https://github.com/TPJHtpjh/Hy3-MCP.git@rhinobird2026#subdirectory=mcp-server/hy3-research-mcp" hy3-research-mcp

# 或内置 stdio 冒烟测试（通过真实 stdio 列出工具）：
python scripts/smoke_stdio.py
```

## 开发与测试

```bash
pip install -e ".[dev]"
pytest    # 所有外部调用均已 mock，无需 GPU / 网络
```

## Demo

![demo](./assets/demo.gif)

*（GIF：在 CodeBuddy 与 Cursor 中调用 deep_research / review_code。）*

## 安全说明

- 代码中不含任何硬编码 API Key，全部由 MCP 客户端通过环境变量注入；
- 日志全部输出到 stderr，stdout 专用于 MCP JSON-RPC 帧；
- `analyze_document` / `review_code` 仅读取客户端显式传入的文件，不写盘。

## 许可证

Apache License 2.0（与 Hy3 一致）。
