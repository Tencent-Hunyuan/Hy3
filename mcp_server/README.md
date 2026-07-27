# Hy3 MCP Server

一个基于官方 MCP Python SDK、通过 `stdio` 运行的 Hy3 工具服务器。它把 Hy3
封装为可由 Cursor、VS Code、CodeBuddy、Cline 等 MCP 客户端复用的知识库问答、
代码评审、数据分析和联网研究工具。

本项目选择 **知识库问答** 作为主要应用场景：读取本地文本、文件和目录，检索
知识库证据，再由 Hy3 生成有依据的回答；同时扩展代码评审、CSV/JSON 分析、
网页搜索/抓取和 SQLite 只读查询。

## Demo 视频

已在两个不同 MCP 客户端中完成真实调用验证：

| 客户端 | Demo | 验证内容 |
|---|---|---|
| Cursor | [▶ 查看 Cursor 连接与调用视频](./cursor连接成功视频.mp4) | 加载本地 stdio Server、发现工具并调用 Hy3 |
| CodeBuddy | [▶ 查看 CodeBuddy 连接与调用视频](./Codebuddy连接成功视频.mp4) | 项目级 MCP 配置、连接 Server 并完成实际工具调用 |

> GitHub 网页无法内嵌播放时，点击链接后选择 **View raw / Download raw file**，
> 或下载视频到本地播放。

## 完成情况

| Issue 要求 | 当前实现 |
|---|---|
| MCP Python/TypeScript SDK | 使用官方 MCP Python SDK 与 `FastMCP` |
| 至少 3 个 tool | 已提供 10 个 tool |
| Hy3 API 完成核心推理 | 所有分析类工具均调用 OpenAI 兼容 Hy3 API |
| 额外数据源/外部工具 | 本地文件、Bing/Tavily 搜索、网页抓取、SQLite |
| 本地 stdio | `hy3-mcp serve` |
| API Key 使用环境变量 | `.env` / `HY3_ENV_FILE`，无硬编码密钥 |
| 至少两个客户端 | Cursor 与 CodeBuddy 已验证并提供视频 |
| 一键安装 | `install.ps1` / `install.sh` |
| README | 安装、配置、客户端示例、工具说明与验证记录 |
| CI | Python 3.10–3.12 lint、测试、wheel 构建 |

## 项目结构

```text
mcp_server/
├── src/hy3_mcp/
│   ├── cli.py              # hy3-mcp 命令行入口
│   ├── client.py           # Hy3 OpenAI 兼容 API 客户端
│   ├── config.py           # 环境变量加载与校验
│   ├── content.py          # 本地文件、目录和结构化数据读取
│   ├── datasources.py      # 网页搜索、网页抓取、SQLite 只读查询
│   └── server.py           # 10 个 MCP tool 的注册与编排
├── tests/                  # 配置、数据源、内容读取和工具注册测试
├── examples/               # Cursor、VS Code、CodeBuddy 配置示例
├── pyproject.toml          # Python 打包、依赖、CLI 和测试配置
├── install.ps1             # Windows 一键安装
├── install.sh              # macOS/Linux 一键安装
├── run_server.ps1          # Windows stdio 启动入口
├── .env.example            # 环境变量模板（不包含真实密钥）
├── cursor连接成功视频.mp4
├── Codebuddy连接成功视频.mp4
└── README.md
```

## 架构

```text
MCP client
  -> stdio -> hy3-mcp
  -> HTTPS  -> OpenAI-compatible Hy3 API
  -> tool result -> MCP client
```

客户端只依赖安装后的 `hy3-mcp` 命令，不依赖 Python 源文件路径。仓库中的
`mcp_server/` 是服务的源码包，而不是某个客户端专用的适配层。

## 工具

| Tool | 用途 |
|---|---|
| `hy3_answer_text` | 基于调用方提供的文本回答、总结、抽取或分类 |
| `hy3_answer_file` | 读取单个本地文本文件并进行有依据的问答 |
| `hy3_answer_directory` | 读取有数量和长度上限的目录文件，完成仓库级问答 |
| `hy3_search_knowledge_base` | 先进行本地关键词检索，再让 Hy3 引用文件与行号生成结论 |
| `hy3_review_diff` | 审查 unified Git diff，输出分级、可执行的评审意见 |
| `hy3_analyze_data` | 分析 CSV/JSON，并给出结论、限制和图表建议 |
| `hy3_compare_files` | 按指定标准比较两个文本文件 |
| `hy3_web_search` | 使用 Tavily API 或 Bing 回退搜索网页，再由 Hy3 综合并引用来源 |
| `hy3_web_fetch` | 安全抓取公开网页正文，再由 Hy3 基于页面回答 |
| `hy3_query_sqlite` | 对本地 SQLite 执行受限只读查询，再由 Hy3 分析结果 |

## 要求

- Python 3.10+
- 可访问的 OpenAI Chat Completions 兼容 Hy3 API
- Windows PowerShell，或 macOS/Linux shell

## 一键安装

Windows：

```powershell
.\mcp_server\install.ps1
```

如果系统的 `python` 不是目标解释器：

```powershell
.\mcp_server\install.ps1 -Python "C:\path\to\python.exe"
```

macOS/Linux：

```bash
sh ./mcp_server/install.sh
```

脚本会在 `mcp_server/.venv` 创建隔离环境，以 wheel 包形式安装 `hy3-mcp`，
并在缺失时从 `.env.example` 创建 `.env`。普通 wheel 安装不会在运行时依赖
仓库绝对路径，也能避开 Windows 中文路径下 editable `.pth` 的编码问题。

也可以手动安装：

```bash
python -m pip install ./mcp_server
hy3-mcp --version
hy3-mcp doctor
```

构建可分发 wheel：

```bash
python -m pip wheel --no-deps --wheel-dir dist ./mcp_server
python -m pip install dist/hy3_mcp-*.whl
```

## 配置

编辑 `mcp_server/.env`：

```dotenv
HY3_BASE_URL=https://tokenhub.tencentmaas.com/v1
HY3_API_KEY=replace-with-your-api-key
HY3_MODEL=hy3
HY3_REASONING_EFFORT=no_think
HY3_TIMEOUT_SECONDS=120
# 可选；配置后网页搜索优先使用 Tavily API，否则使用无需密钥的 Bing 回退。
TAVILY_API_KEY=
```

密钥只从环境变量或 `.env` 读取。仓库的 `.gitignore` 排除了所有 `.env` 文件。

运行配置检查：

```powershell
.\mcp_server\.venv\Scripts\hy3-mcp.exe doctor
```

`doctor` 只报告密钥是否配置，不会打印密钥内容。

三个外部数据源工具的示例：

```text
hy3_web_search(query="Hy3 MCP", question="总结最新相关信息并引用来源")
hy3_web_fetch(url="https://example.com", question="这个页面的主要内容是什么？")
hy3_query_sqlite(
  db_path="D:\\data\\app.db",
  sql="SELECT category, COUNT(*) AS total FROM items GROUP BY category",
  question="哪些类别最多？"
)
```

`hy3_web_fetch` 只允许解析到公网地址的 HTTP/HTTPS URL，并限制重定向、响应体大小
和内容类型；`hy3_query_sqlite` 使用 SQLite 只读连接和 authorizer，只接受查询语句。

## Cursor

仓库已经提供 `.cursor/mcp.json`。完成安装后重新加载 Cursor：

1. 执行 `Developer: Reload Window`。
2. 打开 `Settings > Tools & MCPs`。
3. 启用 `hy3-mcp`。
4. 确认能看到 10 个工具。

Demo：

```text
请调用 hy3_search_knowledge_base：
path：D:\path\to\knowledge-base
query：MCP Hy3 安装
question：根据检索证据总结安装步骤，并标注来源。
```

安装到其他 Cursor 项目时，可使用
[`examples/cursor.mcp.json`](examples/cursor.mcp.json)。当 `hy3-mcp` 不在
`PATH` 时，将 `command` 改为安装环境中 `hy3-mcp` 可执行文件的绝对路径。

## VS Code

仓库已经提供 `.vscode/mcp.json`，使用的是 VS Code 原生 MCP 配置格式
（顶层键为 `servers`，不是 Cursor 的 `mcpServers`）。

1. 安装支持 Agent 模式的 GitHub Copilot Chat，并登录。
2. 运行 `MCP: List Servers`。
3. 选择并启动 `hy3-mcp`，首次启动时确认信任。
4. 打开 Chat 的 Agent 模式，在 `Configure Tools` 中启用 Hy3 工具。
5. 工具发生变化后运行 `MCP: Reset Cached Tools`。

Demo：

```text
#hy3_review_diff 请审查下面的 diff，重点检查正确性、安全性和缺失测试：
<粘贴 git diff>
```

全局安装后也可以执行：

```powershell
code --add-mcp '{"name":"hy3-mcp","command":"hy3-mcp","args":["serve"]}'
```

注意：MCP Server 为 VS Code Agent 提供工具，但不会替换 Copilot Chat 本身的
调度模型。真正的分析步骤由工具内部的 Hy3 API 完成。

## CodeBuddy

完成 `pip install ./mcp_server` 后，在 CodeBuddy 中打开：

```text
CodeBuddy Settings -> MCP -> Add MCP
```

复制 [`examples/codebuddy_mcp_settings.json`](examples/codebuddy_mcp_settings.json)
中的项目级配置。该启动脚本读取 `mcp_server/.env` 中的必要环境变量。安装成功后
Server 应显示绿色状态。请在 **Craft Agent** 中调用，普通 Chat 模式不会调用 MCP。

Demo：

```text
请调用 hy3_analyze_data，分析 D:\data\sales.csv：
找出主要趋势、异常点，并建议一个合适的图表。
```

## CLI

```text
hy3-mcp serve    启动 stdio MCP Server（默认）
hy3-mcp doctor   检查配置，不调用模型
hy3-mcp --version
```

不要在终端中交互式运行 `hy3-mcp serve` 后输入普通文本。stdio 传输使用 MCP
JSON-RPC，通常应由客户端负责启动和通信。

## 开发

```bash
python -m pip install "./mcp_server[dev]"
ruff check mcp_server
pytest mcp_server/tests
```

GitHub Actions 会在 Python 3.10、3.11、3.12 上执行 lint、单元测试和 wheel
构建。CI 不读取 API Key，也不会产生 Hy3 API 调用费用。

## 客户端验证记录

| 客户端 | 状态 | 验证内容 |
|---|---|---|
| Cursor | 已验证 | 发现 10 个工具并实际调用 Hy3；见顶部 Demo 视频 |
| CodeBuddy | 已验证 | 项目级 stdio MCP 配置与实际工具调用；见顶部 Demo 视频 |
| VS Code | 待人工录屏验证 | 已提供原生 `.vscode/mcp.json` 与一键安装 |

Cursor 与 CodeBuddy 已满足“至少两个不同 MCP 客户端”的验证要求。VS Code 配置
作为额外兼容示例提供，不作为本次验收的必要条件。

## 安全与限制

- 工具只读取调用参数指定的本地文件，不写入或删除文件。
- 目录读取会跳过 `.git`、虚拟环境、缓存和 `node_modules`。
- 文件数、字符数、搜索结果和数据行数均有上限。
- CSV/JSON 分析是有界样本分析；结果不应替代完整统计计算。
- 不要将真实 API Key 写进客户端示例或提交到 Git。
