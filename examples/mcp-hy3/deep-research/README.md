# Hy3 Deep Research MCP

基于腾讯 Hy3 的深度研究 MCP Server。它把研究主题拆成搜索计划、并发检索网页来源、去重并重新编号，再让 Hy3 基于证据生成带引用的分析报告。

## 功能

暴露 4 个 MCP tools：

| Tool | 作用 |
| --- | --- |
| `search_web` | 结构化网页搜索 |
| `plan_research` | 用 Hy3 生成研究计划与搜索查询 |
| `analyze_sources` | 基于给定来源做证据分析 |
| `deep_research` | 端到端：规划 → 搜索 → 去重编号 → 分析 |

`deep_research` 会：

- 并发执行多个搜索查询
- 容忍部分查询失败（记录到 `failed_queries`）
- 按规范化 URL 去重，并将来源全局编号为 `S1`、`S2`...
- 限制最多 20 条来源
- 校验分析结果中的引用必须落在已知来源上

## 环境要求

- Python >= 3.10
- [uv](https://docs.astral.sh/uv/)
- 可用的 Hy3 API Key（TokenHub / OpenAI 兼容接口）

## 一键安装

```bash
cd examples/mcp-hy3/deep-research
uv sync --extra dev
cp .env.example .env
```

编辑 `.env`：

```bash
HY3_API_KEY=your_api_key_here
HY3_BASE_URL=https://tokenhub.tencentmaas.com/v1
HY3_MODEL=hy3
```

## 本地验证

格式检查与单测：

```bash
uv run ruff format .
uv run ruff check .
uv run pytest -q
```

快速冒烟（会调用真实搜索与 Hy3）：

```bash
uv run python -c 'import asyncio; from hy3_deep_research_mcp.research import run_deep_research; print(asyncio.run(run_deep_research("腾讯 Hy3 模型", 2, 2)).model_dump_json(indent=2))'
```

启动 MCP Server：

```bash
uv run hy3-deep-research-mcp
```

用 MCP Inspector 调试：

```bash
npx -y @modelcontextprotocol/inspector uv run hy3-deep-research-mcp
```

## MCP 客户端配置

本项目以 **Cursor** 和 **CodeBuddy** 作为两种验证客户端。  
把下面配置里的路径改成你本机的绝对路径（示例目录：`.../Hy3/examples/mcp-hy3/deep-research`）。

### Cursor

打开 Cursor Settings → MCP，新增 server，或编辑 MCP JSON：

```json
{
  "mcpServers": {
    "hy3-deep-research": {
      "command": "uv",
      "args": [
        "--directory",
        "/ABS/PATH/TO/Hy3/examples/mcp-hy3/deep-research",
        "run",
        "hy3-deep-research-mcp"
      ],
      "env": {
        "HY3_API_KEY": "your_api_key_here",
        "HY3_BASE_URL": "https://tokenhub.tencentmaas.com/v1",
        "HY3_MODEL": "hy3"
      }
    }
  }
}
```

### CodeBuddy

在 CodeBuddy 的 MCP / Tools 配置中加入同样的 stdio 启动项：

```json
{
  "mcpServers": {
    "hy3-deep-research": {
      "command": "uv",
      "args": [
        "--directory",
        "/ABS/PATH/TO/Hy3/examples/mcp-hy3/deep-research",
        "run",
        "hy3-deep-research-mcp"
      ],
      "env": {
        "HY3_API_KEY": "your_api_key_here",
        "HY3_BASE_URL": "https://tokenhub.tencentmaas.com/v1",
        "HY3_MODEL": "hy3"
      }
    }
  }
}
```

每个客户端建议按下面顺序验证：

1. 工具列表可见：`search_web` / `plan_research` / `analyze_sources` / `deep_research`
2. `plan_research` 返回 `search_queries`
3. `search_web` 返回带 `source_id` 的结果
4. `analyze_sources` 基于来源输出 findings
5. `deep_research` 返回完整 `DeepResearchReport`（sources 为 `S1`、`S2`...）

## 项目结构

```text
deep-research/
├── pyproject.toml
├── .env.example
├── README.md
├── docs/
│   ├── demo.mov
│   ├── demo-cursor.jpeg
│   └── demo-codebuddy.jpeg
├── src/hy3_deep_research_mcp/
│   ├── server.py        # MCP tools
│   ├── search.py        # 网页搜索
│   ├── hy3_client.py    # Hy3 OpenAI 兼容客户端
│   ├── research.py      # 规划 / 分析 / deep research 编排
│   └── models.py        # Pydantic 模型
└── tests/
    ├── test_research.py
    └── test_server.py
```

## 开发说明

- 密钥只放在 `.env`，不要提交到 Git（已在 `.gitignore`）
- 单测使用 `FakeHy3Client` mock 模型响应，并用 monkeypatch 替换 `search_web`
- 如需扩展工具，优先保持输入输出为可 JSON 序列化的结构化数据

## Demo

端到端演示视频：

- [docs/demo.mov](docs/demo.mov)

客户端截图：

| 客户端 | 截图 |
| --- | --- |
| Cursor | ![Cursor deep_research](docs/demo-cursor.jpeg) |
| CodeBuddy | ![CodeBuddy deep_research](docs/demo-codebuddy.jpeg) |

## 客户端验证记录

### Cursor

- 日期：2026-07-26
- 配置：MCP server `hy3-deep-research` 已连接
- 验证结果：
  - [x] 4 个 tools 可见
  - [x] `deep_research` 成功返回研究报告
  - [x] 对话中成功调用 `hy3-deep-research` / `deep_research`
  - [x] 结果包含研究计划、发现与来源引用
- 截图：`docs/demo-cursor.jpeg`
- 演示视频：`docs/demo.mov`

### CodeBuddy

- 日期：2026-07-26
- 配置：MCP server `hy3-deep-research` 已连接
- 验证结果：
  - [x] 4 个 tools 可见
  - [x] `deep_research` 成功返回研究报告
  - [x] 工具状态显示「运行成功」
  - [x] 结果包含研究计划、发现与来源引用
- 截图：`docs/demo-codebuddy.jpeg`
