# Hy3 Forge 开发智能体 MCP Server

Hy3 Forge 是一个本地 stdio 模式运行的开发智能体 MCP Server。它把最新技术研究、受约束代码实现和变更风险审查组合成一条完整的 AI 开发工作流：先用实时证据理解问题，再在用户确认的边界内实现，最后对真实 Git diff 主动寻找 Bug 和回归。

它不是三个松散的提示词，也不是让模型自由修改项目的脚本集合。Hy3 Forge 将 Hy3 的联网、推理和代码能力放入可追溯的工程流程中，让每一步都有清晰的输入、范围、证据和结果。

```text
最新官方资料与版本证据
    -> 受用户确认保护的实现契约
        -> 真实 Git diff 的独立 Bug 审查
```

## 为什么需要 Hy3 Forge

在真实 AI 开发中，常见问题并不只是“模型会不会写代码”：

- 文档、API 和模型能力变化很快，依赖训练知识容易使用过期信息。
- 用户明确要求“不改接口”“只动两个文件”“不加依赖”，模型在长任务或修复过程中仍可能越界。
- 一段代码即使通过语法检查、也满足文件范围，依然可能引入逻辑 Bug、边界错误、兼容性回归或安全风险。
- 搜索、代码生成、测试和审查散落在不同对话步骤中，缺少统一的证据、确认和 Git 状态记录。

Hy3 Forge 为这些问题提供三个可独立调用、也可串联协作的 MCP Tool。它让 AI 开发从“给出答案或直接改代码”转向“基于资料、受控写入、独立复核”的工程闭环。

## 三个 Tool

### Tool1：`deep_research`

深度研究助手。用户提出自然语言技术问题后，Tool1 让 Hy3 联网定位资料，安全抓取网页正文，识别版本、发布日期、章节和 API 信息，再生成带来源与逐字引文的研究报告。

适合最新文档、指定版本用法、发布信息、API 接入、升级差异和技术选型。它支持互补查询、全局搜索预算、并发抓取、一次定向追搜、版本核验、来源冲突识别和研究统计。

详细说明：[docs/Tool1_深度研究助手.md](docs/Tool1_深度研究助手.md) | [English](docs/Tool1_Deep_Research.md)

### Tool2：`implement_with_constraints`

约束守护式代码实现助手。它先把用户的自然语言需求和项目事实编译为可审阅的变更契约，清楚列出目标、允许文件、禁止文件、接口与依赖规则、验证要求和潜在歧义。只有用户明确确认契约后，Hy3 才能生成并写入修改。

Tool2 在实现过程中持续验证 Git 基线、文件范围、敏感路径、Python 语法、公开接口、依赖、内部 API 和用户确认的只读测试；失败候选会回滚并得到定向修复反馈。

详细说明：[docs/Tool2_约束守护式实现助手.md](docs/Tool2_约束守护式实现助手.md) | [English](docs/Tool2_Constrained_Implementation.md)

### Tool3：`review_code_changes`

代码变更风险审查助手。它读取真实 Git diff、修改前后代码、调用方、测试和配置上下文，让 Hy3 主动寻找 Bug、行为回归、异常与边界遗漏、跨文件影响、兼容性问题、安全风险和测试缺口。

每条明确问题都绑定真实文件、行号和实质证据，并提供影响说明、最小修复方向和针对性的测试建议。Tool3 全程只读，不会格式化、写入或改变 Git 状态。

详细说明：[docs/Tool3_代码变更风险审查助手.md](docs/Tool3_代码变更风险审查助手.md) | [English](docs/Tool3_Code_Change_Risk_Review.md)

## 目录结构

```text
mcp_server/
├── src/
│   └── hy3_dev_mcp/
│       ├── server.py                         # MCP Server 入口，注册三个 Tool
│       ├── config.py                         # 环境变量与运行配置
│       └── features/
│           ├── deep_research/                # Tool1：深度研究
│           ├── constrained_implementation/   # Tool2：受约束实现
│           └── code_change_review/           # Tool3：变更风险审查
├── tests/                                    # 单元与集成测试、固定 fixture
├── docs/                                     # 三个 Tool 的中英文详细文档
├── install.ps1                               # 安装/重装/状态检查
├── api_key.ps1                               # 单独配置或更新 Hy3 凭据
├── uninstall.ps1                             # 卸载本地 runtime 与 .env
├── pyproject.toml                            # Python 包与依赖声明
├── README_CN.md                              # 本中文首页
└── README.md                                 # English overview
```

安装后，运行时虚拟环境默认创建在 `mcp_server` 同级目录：

```text
Hy3/
├── mcp_server/
└── hy3_mcp_runtime/
    └── .venv/
```

运行时不需要把虚拟环境提交到仓库。

## 安装与部署

### 1. 前置条件

- Windows PowerShell
- Python `3.10+` 已安装并可通过 `python` 命令访问
- 可用的 Hy3 TokenHub API Key
- 一个支持 stdio MCP 的客户端，例如 Codex 或 Trae

不需要手动创建虚拟环境、手动安装 Python 包或单独安装三个 Tool。

### 2. 一键安装 Server

在 PowerShell 中进入本目录：

```powershell
cd D:\桌面\腾讯混元\Hy3\mcp_server
.\install.ps1
```

安装脚本会自动：

1. 在同级 `hy3_mcp_runtime\.venv` 创建隔离运行环境。
2. 以 editable 方式安装当前 `mcp_server` 源码。
3. 输出当前机器可直接使用的 MCP stdio 配置。
4. 不索取、不写入 API Key。

如果 PowerShell 执行策略拦截脚本，可以使用：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
```

### 3. 单独配置 Hy3 凭据

安装完成后，再执行：

```powershell
.\api_key.ps1
```

脚本会安全地提示输入 `HY3_API_KEY`，并将本机运行配置写入 `mcp_server\.env`。该文件已被 `.gitignore` 忽略，不应提交、公开或打包。

默认连接配置为 TokenHub OpenAI 兼容入口和 `hy3` 模型。需要明确覆盖服务地址或模型名时：

```powershell
.\api_key.ps1 `
  -Hy3BaseUrl "https://tokenhub.tencentmaas.com/v1" `
  -Hy3Model "hy3"
```

`.env` 中的运行配置为：

```text
HY3_API_KEY=...
HY3_BASE_URL=https://tokenhub.tencentmaas.com/v1
HY3_MODEL=hy3
HY3_WEB_SEARCH_MODEL=hy3
```

Tool1 使用 `HY3_WEB_SEARCH_MODEL` 发起联网发现；未单独指定时，它会复用 `HY3_MODEL`。

### 4. 配置 MCP 客户端

每次运行 `install.ps1` 都会打印当前机器的准确配置。将输出中的 `command`、`args`、`cwd` 原样填入 Codex、Trae 或其他 stdio MCP 客户端，不要手工猜测 Python 路径。

配置结构如下，实际路径以安装脚本输出为准：

```json
{
  "mcpServers": {
    "hy3-dev-mcp": {
      "command": "D:\\桌面\\腾讯混元\\Hy3\\hy3_mcp_runtime\\.venv\\Scripts\\python.exe",
      "args": ["-m", "hy3_dev_mcp"],
      "cwd": "D:\\桌面\\腾讯混元\\Hy3\\mcp_server"
    }
  }
}
```

保存客户端配置后，重启或重新连接该 MCP Server。客户端应发现三个 Tool：`deep_research`、`implement_with_constraints`、`review_code_changes`。

### 5. 检查、更新与卸载

检查 runtime、配置和活动 MCP 进程：

```powershell
.\install.ps1 -Status
```

源码更新后，关闭 MCP 客户端，再重建受控 runtime：

```powershell
.\install.ps1 -Reinstall
```

卸载 runtime 与本机 `.env`，但保留源码目录：

```powershell
.\uninstall.ps1
```

若只想更新 API Key，无需重装或卸载，重复运行 `.\api_key.ps1` 即可。

## 在客户端中使用

安装、配置并重连后，用户直接用自然语言与客户端对话。Agent 会调用对应 MCP Tool。

### 使用 Tool1 研究最新资料

```text
查找 DeepSeek V4 Flash 正式版更新时间，以及 API 接入文档。
```

Agent 调用 `deep_research`，Tool1 由 Hy3 联网、抓取正文并返回来源、引文、版本依据和研究结论。

### 使用 Tool2 受控实现

```text
项目路径：D:/project
只允许修改 src/client.py 和 tests/test_client.py；不改公开接口；不新增依赖。
为客户端增加超时重试。先给我变更契约。
```

首次调用只返回契约，不会写文件。用户审阅后说：

```text
确认执行刚才的契约。
```

Agent 会携带上轮真实返回的 `contract_id` 发起确认。Tool2 成功后返回本次 diff、变更文件和逐项约束证据。

### 使用 Tool3 主动找 Bug

```text
项目路径：D:/project
审查当前未提交的 Git 变更，重点找 Bug、行为回归、兼容性问题和测试缺口。
只读审查，不修改文件。
```

Tool3 会审查真实 diff 与相关上下文，返回按严重程度排序的发现；每一项都包含路径、行号、证据、影响、最小修复和测试建议。

## 推荐工作流

三个 Tool 可以按需要单独使用，也可以串联为完整开发闭环：

```text
1. Tool1：研究当前官方文档、版本、API 和实现约束
2. Tool2：把需求编译为用户确认的变更契约并受控实现
3. Tool3：基于真实 Git diff 独立寻找 Bug、回归和测试缺口
4. 开发者：决定修复、接受、补充验证或提交变更
```

例如，先用 Tool1 确认一个 SDK 的最新参数和版本差异；再用 Tool2 限定允许修改的源码和测试文件实现升级；最后用 Tool3 审查最终 diff，确认没有遗漏调用方、异常路径或兼容性问题。

## 验证状态

Hy3 Forge 已完成以下客户端联调与真实流程验证：

- **Codex**：三个 Tool 均已实际调用。
  - Tool1 已完成 Hy3 联网搜索、官方网页正文抓取、引文绑定和研究报告验证。
  - Tool2 已完成“自然语言需求 -> 契约 -> 明确确认 -> Hy3 实现 -> 约束校验 -> diff 返回”的真实流程验证。
  - Tool3 已对真实 Git diff 进行只读审查，并实际发现构造的未知单播转发逻辑回归。
- **Trae**：已完成 MCP 客户端接入与 Server 加载验证。

本地测试目录还包含覆盖 Tool 注册、文档提取、来源安全、契约确认、失败回滚、diff 审查、只读检查与脱敏规则的单元和集成测试。

## 安全与运行原则

- Server 使用本地 stdio 通信，不需要公开部署端口。
- API Key 只从本机 `.env` / 环境变量加载，源码中不硬编码真实凭据。
- Tool1 仅把通过公网安全校验并成功提取正文的页面作为研究证据。
- Tool2 未经用户确认不会写入；确认后也只能在契约允许范围内修改。
- Tool3 全程只读，并通过 Git 状态前后对比证明审查不改写项目。
- `.env`、虚拟环境、缓存、编译产物和真实凭据均不应提交到 Git。

## 文档索引

- [Tool1 中文详细文档](docs/Tool1_深度研究助手.md)
- [Tool2 中文详细文档](docs/Tool2_约束守护式实现助手.md)
- [Tool3 中文详细文档](docs/Tool3_代码变更风险审查助手.md)
- [Tool1 English Documentation](docs/Tool1_Deep_Research.md)
- [Tool2 English Documentation](docs/Tool2_Constrained_Implementation.md)
- [Tool3 English Documentation](docs/Tool3_Code_Change_Risk_Review.md)

Hy3 Forge 的目标很直接：让 AI 参与开发时，知识来自当前资料，写入遵循用户确认，质量由真实变更审查。

