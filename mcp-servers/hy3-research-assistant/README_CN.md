# hy3-research-assistant-mcp

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![MCP](https://img.shields.io/badge/MCP-Compatible-green)](https://modelcontextprotocol.io/)

开源、即插即用的 **MCP Server**，将 [腾讯 Hy3](https://github.com/Tencent-Hunyuan/Hy3) 295B 参数推理模型封装为 **深度研究助手**，接入任何支持 MCP 的 AI 客户端。

接入 **CodeBuddy**、**WorkBuddy**、**Cursor**、**Cline** 等客户端后可获得：

- **网页搜索**（DuckDuckGo，无需 API Key）收集资料
- **本地文档读取** 作为知识库上下文
- **Hy3 深度分析** 可配置推理深度
- **报告合成** 支持 brief / detailed / executive 三种格式
- **一键研究流水线**（搜索 → 分析 → 报告）

> **应用场景**：深度研究助手 — 搜索 + Hy3 分析 + 结论生成

---

## 架构

```
MCP 客户端 (CodeBuddy / Cursor / Cline / ...)
        │  stdio 传输
        ▼
hy3-research-assistant-mcp
        │
        ├── search_web ──────► DuckDuckGo（外部数据源，无需 Key）
        ├── read_document ───► 本地文件系统
        ├── deep_analyze ────► Hy3 API（OpenAI 兼容）
        ├── synthesize_report ► Hy3 API
        └── research_pipeline ► 以上全部
```

---

## 一键安装

### Windows

```powershell
cd mcp-servers/hy3-research-assistant
.\install.ps1
```

### macOS / Linux

```bash
cd mcp-servers/hy3-research-assistant
chmod +x install.sh && ./install.sh
```

---

## 环境变量

| 变量 | 默认值 | 说明 |
|---|---|---|
| `HY3_BASE_URL` | `http://127.0.0.1:8000/v1` | vLLM / SGLang / TokenHub / OpenRouter 端点 |
| `HY3_API_KEY` | `EMPTY` | API Key（本地服务用 `"EMPTY"`） |
| `HY3_MODEL` | `hy3` | 模型名称 |
| `HY3_ALLOWED_ROOTS` | *(未设置)* | 可选：限制 `read_document` 可访问的目录 |

---

## MCP 客户端配置

### CodeBuddy / WorkBuddy

将 `configs/codebuddy.mcp.json` 复制到项目根目录为 `.mcp.json`。

**CLI 添加命令：**

```bash
codebuddy mcp add hy3-research-assistant \
  --command uvx \
  --args "--from" "mcp-servers/hy3-research-assistant" "hy3-research-assistant-mcp" \
  --env HY3_BASE_URL=http://127.0.0.1:8000/v1 \
  --env HY3_API_KEY=EMPTY \
  --env HY3_MODEL=hy3
```

**Demo 提示词：**

```
使用 hy3-research-assistant 的 search_web 搜索 "Hy3 MoE 架构优势"，
然后用 deep_analyze 结合搜索结果进行深度分析。
```

### Cursor

将 `configs/cursor.mcp.json` 合并到 `~/.cursor/mcp.json` 或项目 `.cursor/mcp.json`。

**Demo 提示词：**

```
调用 research_pipeline 工具，topic 为 "对比 MoE 与 Dense LLM 架构"，
report_format 为 "brief"。
```

---

## 可用工具

| 工具 | 功能 | 外部依赖 |
|---|---|---|
| `search_web` | DuckDuckGo 网页搜索 | DuckDuckGo（无需 Key） |
| `read_document` | 读取本地文档 | 本地文件系统 |
| `deep_analyze` | Hy3 深度分析 | Hy3 API |
| `synthesize_report` | Hy3 报告生成 | Hy3 API |
| `research_pipeline` | 端到端研究流水线 | 以上全部 |

详细参数说明见 [README.md](README.md)。

---

## 验证与 Demo

```bash
# 单元测试
pip install -e ".[dev]" && pytest tests/ -v

# Demo（无需 Hy3，仅验证搜索和文件读取）
SKIP_HY3=1 python examples/demo_client.py

# 完整 Demo（需要 Hy3 端点）
python examples/demo_client.py
```

Demo 录制说明见 [demos/DEMO.md](demos/DEMO.md)。

---

## 许可证

Apache 2.0 — 见 [LICENSE](LICENSE)。
