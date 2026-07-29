# Hy3 MCP Server - 深度研究助手

将腾讯混元 Hy3 模型的能力封装为 MCP (Model Context Protocol) Server，
供 CodeBuddy、Cursor等支持 MCP 协议的客户端即插即用。

---

## 目录

- [场景介绍](#场景介绍)
- [功能说明](#功能说明)
- [演示效果](#演示效果)
- [用户操作流程](#用户操作流程)
- [前置条件](#前置条件)
- [快速开始](#快速开始)
- [MCP 客户端配置](#mcp-客户端配置)
- [使用示例](#使用示例)
- [错误处理](#错误处理)
- [安全说明](#安全说明)
- [项目结构](#项目结构)
- [技术栈](#技术栈)

---

## 场景介绍

深度研究助手：从搜索资料到生成报告，全自动完成。

| 步骤 | 做什么 | 谁来做的 |
|:-----|:-------|:---------|
| 查资料 | 网上搜索或抓取指定网页 | 搜索引擎 / HTTP 请求 |
| 分析 | 阅读资料，梳理脉络，找出关键发现 | Hy3 (reasoning_effort=high) |
| 出报告 | 按指定格式整理成文档 | Hy3 (reasoning_effort=no_think) |

### 验证客户端

| 客户端 | 状态 |
|:-------|:-----|
| CodeBuddy | 全部 4 个 Tool 调用成功 |
| Cursor | 全流程验证通过 |

---

## 功能说明

### Tool 列表

| Tool | 名称 | 输入 | 输出 |
|:-----|:-----|:-----|:-----|
| Tool 1 | search_web | query, max_results | 搜索结果列表 [{title, url, snippet}] |
| Tool 2 | fetch_url | url, max_length | 网页正文 {title, content, url} |
| Tool 3 | deep_analyze | topic, context, focus | 深度分析文本 |
| Tool 4 | generate_report | title, analysis, format_type | Markdown 报告 |

### 报告格式

| 格式 | 适用场景 | 内容结构 |
|:-----|:---------|:---------|
| 详细报告 | 正式调研 | 摘要 -> 背景 -> 发现 -> 分析 -> 建议 -> 参考 |
| 精简摘要 | 快速了解 | 核心结论 + 3~5 个要点 |
| PPT 大纲 | 汇报准备 | 封面 -> 目录 -> 分页内容 -> 总结 |

---

## 演示效果

**Demo 视频：** 
<video controls width="600" src="assets/demo.mp4"></video>

### 示例输出

下面是系统自动生成的一份研究报告（节选标题结构），完整报告涵盖 RAG 技术的六大核心趋势、架构变革和落地实践：

[查看完整报告](assets/RAG技术2025-2026发展趋势深度研究报告.md)

```text
RAG技术2025-2026最新发展趋势深度研究报告
├── 1. 摘要
├── 2. 背景与演进脉络
├── 3. 六大核心趋势
├── 4. 架构变革
├── 5. 落地实践
├── 6. 深度分析
├── 7. 结论与建议
└── 8. 参考资料
```

---

## 用户操作流程

用户通过自然语言向 MCP 客户端（如 CodeBuddy、Cursor）提出研究需求，系统自动完成资料收集、深度分析和报告生成三个步骤。

### 第一步：资料收集

系统根据用户输入自动选择数据源：

- **search_web**：用户给出关键词时，优先通过 Bing 搜索获取网页摘要；Bing 不可用时自动切换 DuckDuckGo
- **fetch_url**：用户给出具体 URL 时，直接发起 HTTP 请求抓取目标网页的正文内容

### 第二步：深度分析

将第一步收集的资料作为上下文，调用 Hy3 模型（reasoning_effort=high）进行分析。Hy3 基于参考材料梳理技术脉络、识别关键发现、指出矛盾或不足之处，输出结构化的分析结论。

### 第三步：报告生成

将分析结论作为输入，调用 Hy3 模型（reasoning_effort=no_think）按指定格式输出研究报告。支持三种格式：

- **详细报告**：包含摘要、背景、主要发现、深度分析、结论与建议、参考资料六个章节
- **精简摘要**：核心结论加 3~5 个关键要点
- **PPT 大纲**：分页结构，每页一个主题

### 三种使用场景

| 场景 | 用户输入 | 系统响应 |
|:-----|:---------|:---------|
| 搜索与分析 | "帮我查查 2024 年 AI 编程工具有哪些，分析一下优缺点" | search_web 检索资料 -> deep_analyze 对比分析 |
| 链接抓取与分析 | "看看这篇文章 https://example.com/ai-report 总结核心观点" | fetch_url 抓取正文 -> deep_analyze 总结 |
| 自主提供资料 | 粘贴一段文字要求分析 | 跳过搜索，直接进入 deep_analyze |

---

## 前置条件

- Python >= 3.10
- 腾讯云 TokenHub API Key

### 获取 API Key

1. 登录 [腾讯云 TokenHub 控制台](https://console.cloud.tencent.com/tokenhub)
2. 创建 API Key（格式: sk-xxxxxxxx）
3. 记录以下信息：
   - HY3_BASE_URL: `https://tokenhub.tencentmaas.com/v1`
   - HY3_API_KEY: 你创建的 Key
   - HY3_MODEL_NAME: `hy3`

---

## 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/<你的用户名>/Hy3.git
cd Hy3/mcp-server
```

### 2. 创建虚拟环境并安装依赖

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS / Linux
python -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. 配置环境变量

```bash
cp .env.example .env
```

编辑 .env 文件：

```ini
HY3_BASE_URL=https://tokenhub.tencentmaas.com/v1
HY3_API_KEY=sk-your-api-key-here
HY3_MODEL_NAME=hy3
```

### 4. 验证安装

```bash
# 测试 Hy3 API 连通性
python -c "
from openai import OpenAI
client = OpenAI(base_url='https://tokenhub.tencentmaas.com/v1', api_key='sk-xxx')
resp = client.chat.completions.create(model='hy3', messages=[{'role':'user','content':'你好'}])
print(resp.choices[0].message.content)
"
```

---

## MCP 客户端配置

### CodeBuddy

在项目根目录创建 `.codebuddy/mcp.json`：

```json
{
  "mcpServers": {
    "hy3-deep-research": {
      "command": ".venv\\Scripts\\python.exe",
      "args": ["mcp-server\\src\\hy3_mcp_server.py"],
      "env": {
        "HY3_BASE_URL": "https://tokenhub.tencentmaas.com/v1",
        "HY3_API_KEY": "sk-your-api-key-here",
        "HY3_MODEL_NAME": "hy3"
      }
    }
  }
}
```

> 截图：

![CodeBuddy MCP 面板](assets/codebuddy-mcp.png)

### Cursor

在项目根目录创建 `.cursor/mcp.json`：

```json
{
  "mcpServers": {
    "hy3-deep-research": {
      "command": ".venv\\Scripts\\python.exe",
      "args": ["mcp-server\\src\\hy3_mcp_server.py"],
      "env": {
        "HY3_BASE_URL": "https://tokenhub.tencentmaas.com/v1",
        "HY3_API_KEY": "sk-your-api-key-here",
        "HY3_MODEL_NAME": "hy3"
      }
    }
  }
}
```

> 截图：

![Cursor MCP 面板](assets/cursor-mcp.png)

配置成功后，MCP 面板应显示 4 个 Tool 在线


## 使用示例

### 完整研究流程

在 CodeBuddy / Cursor 中输入：

```
帮我调研一下 RAG 技术的最新发展，生成一份详细报告
```

系统会自动依次执行：

1. search_web("RAG 技术 最新发展") -> 搜索结果
2. deep_analyze("RAG 技术发展趋势", 搜索结果, "技术趋势") -> 分析结论
3. generate_report("RAG 技术发展趋势研究报告", 分析结论, "详细报告") -> 最终报告

---



## 错误处理

搜索失败时，系统会返回详细的诊断信息：

```json
{
  "error": "搜索失败",
  "detail": {
    "bing": "连接超时",
    "duckduckgo": "连接失败"
  },
  "suggestion": "可尝试直接提供资料给 deep_analyze 进行分析"
}
```

建议排查方向：

1. **改用 fetch_url**：如果知道具体链接，直接抓取网页内容
2. **手动提供资料**：直接把内容粘贴到 deep_analyze 的 context 参数中

---

## 安全说明

- API Key 通过环境变量传入，源码中无任何硬编码密钥
- .env、mcp.json 等含密钥文件均已加入 .gitignore
- .env.example 使用占位符，不含真实密钥

---

## 项目结构

```
mcp-server/
├── .env.example
├── requirements.txt
├── pyproject.toml
├── README.md
└── src/
    ├── __init__.py
    ├── hy3_mcp_server.py   # MCP Server 主入口
    ├── hy3_client.py       # Hy3 API 客户端封装
    └── tools/
        ├── __init__.py
        ├── search_web.py       # Tool 1: 网络搜索
        ├── fetch_url.py        # Tool 2: URL 抓取
        ├── deep_analyze.py     # Tool 3: 深度分析
        └── generate_report.py  # Tool 4: 报告生成
```

---

## 技术栈

| 技术 | 用途 |
|:-----|:-----|
| MCP Python SDK | MCP 协议实现 |
| openai | Hy3 API 调用（OpenAI 兼容接口） |
| duckduckgo_search | 搜索引擎（备用） |
| httpx | HTTP 客户端（搜索 + URL 抓取） |
| python-dotenv | 环境变量加载 |

---


