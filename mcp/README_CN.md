简体中文&nbsp;｜&nbsp;<a href="README.md">English</a>

# Hy3 数据分析师 — MCP Server

一个 [MCP](https://modelcontextprotocol.io) 服务器，把本地 **CSV/JSON** 数据变成
**由 Hy3 驱动、且有数据支撑的分析**与**图表建议**。任何支持 MCP 的客户端
（CodeBuddy / WorkBuddy / Cursor / Cline …）都能即插即用，无需额外开发即可加载数据集、
计算精确统计量，并让 [Hy3](https://github.com/Tencent-Hunyuan/Hy3) 解读数据含义。

- **本地 stdio 运行** —— 无需公网部署。
- **不硬编码任何密钥** —— Hy3 API Key 仅通过环境变量 `HY3_API_KEY` 传入。
- **结果有据可依** —— 大模型是在 pandas 计算出的统计量上推理，而非直接读原始数据，
  所以结论引用的是真实数字，而不是凭空猜测。

> 为 2026 犀牛鸟开源活动而建（`rhinobird2026` 分支）。

## 工具一览

| 工具 | 类型 | 作用 |
|------|------|------|
| `load_dataset` | 数据 | 加载本地 `.csv/.tsv/.json/.jsonl/.parquet` 文件；返回 `dataset_id` + 结构摘要。 |
| `list_datasets` | 数据 | 列出当前会话已加载的数据集。 |
| `profile_dataset` | 数据 | 描述性统计：字段类型、空值/唯一值计数、`describe()`、Top 类别、相关系数。 |
| `query_dataset` | 数据 | 安全的分组/聚合/过滤（`sum, mean, median, min, max, count, std, var, nunique`），不执行任意代码。 |
| `analyze_data` | **Hy3** | 构建紧凑的统计画像，交给 Hy3（reasoning_effort=high）产出有据可依的书面分析。 |
| `describe_chart` | **Hy3** | 推荐图表，并返回可直接渲染的 **Vega-Lite** 规范。 |

前四个是确定性工具，**无需** API Key —— 很适合先做测试。`analyze_data` 与
`describe_chart` 会调用 Hy3 API，需要 `HY3_API_KEY`。

**外部数据源 / 工具：** 本地文件读取（pandas）+ 内存中的安全查询引擎 —— 除了发送给你所配置
的 Hy3 端点的紧凑统计量外，数据不会离开你的机器。

## 环境要求

- Python ≥ 3.10
- 一个 Hy3 的 OpenAI 兼容端点（腾讯托管 API **或** 自建 vLLM/SGLang，见
  [Hy3 部署文档](https://github.com/Tencent-Hunyuan/Hy3#deployment)）。
- 推荐用 [`uv`](https://docs.astral.sh/uv/)/`uvx` 或 `pipx` 实现一键安装。

## 安装（一键，无需发布）

**方式 A —— `uvx`（推荐，零安装）：** 把 MCP 客户端的启动命令设为

```bash
uvx --from "git+https://github.com/Tencent-Hunyuan/Hy3.git@rhinobird2026#subdirectory=mcp" hy3-data-analyst
```

**方式 B —— `pipx`：**

```bash
pipx install "git+https://github.com/Tencent-Hunyuan/Hy3.git@rhinobird2026#subdirectory=mcp"
hy3-data-analyst        # 提供控制台命令
```

**方式 C —— 本地 / 开发：**

```bash
cd mcp
uv pip install -e ".[test]"   # 或：pip install -e ".[test]"
hy3-data-analyst              # 运行 stdio 服务器
```

> **合并前的复现方式：** 上游 `Tencent-Hunyuan/Hy3` 仓库尚未合入本代码，因此上面的 git 地址
> 在 PR 合并前不可用。合并前请改用**本地路径**（`uvx --from /本地/路径/到/mcp hy3-data-analyst`）
> 或**你 fork 的分支**
> （`git+https://github.com/<你的用户名>/Hy3.git@feat/hy3-data-analyst-mcp#subdirectory=mcp`）。

## 配置（环境变量）

| 变量 | 必填 | 默认值 | 说明 |
|------|:---:|--------|------|
| `HY3_API_KEY` | ✅（LLM 工具需要） | — | 你的 Hy3 API Key。**绝不硬编码。** |
| `HY3_BASE_URL` | | `https://tokenhub.tencentmaas.com/v1` | OpenAI 兼容的 base URL。自建：`http://127.0.0.1:8000/v1`。 |
| `HY3_MODEL` | | `hy3` | 你的端点提供的模型 id。 |
| `HY3_REASONING_EFFORT` | | `high` | `high` \| `low` \| `no_think`。留空则不发送该字段。 |
| `HY3_TEMPERATURE` | | `0.9` | Hy3 推荐默认值。 |
| `HY3_TOP_P` | | `1.0` | Hy3 推荐默认值。 |
| `HY3_MAX_TOKENS` | | （不设） | 可选的回复上限。 |
| `HY3_TIMEOUT` | | `120` | 请求超时（秒）。 |
| `HY3_DATA_DIR` | | （不设） | 将文件读取限制在此目录内（推荐）。 |
| `HY3_MAX_FILE_MB` | | `50` | 超出则拒绝加载。 |
| `HY3_MAX_ROWS` | | `100000` | 超出则加载时截断。 |

模板见 [`.env.example`](.env.example)。

> **端点说明：** 上表 `HY3_BASE_URL`/`HY3_MODEL` 是腾讯托管的默认值。请在混元 API 控制台确认
> 你账号可用的确切模型 id，并据此设置 `HY3_MODEL`。如果你的端点不接受 `chat_template_kwargs`
> 字段，请设 `HY3_REASONING_EFFORT=`（留空）以省略它。

## 客户端配置

### Cursor

加入 `~/.cursor/mcp.json`（全局）或 `.cursor/mcp.json`（项目级）。完整示例见
[`configs/cursor.mcp.json`](configs/cursor.mcp.json)。

```json
{
  "mcpServers": {
    "hy3-data-analyst": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/Tencent-Hunyuan/Hy3.git@rhinobird2026#subdirectory=mcp", "hy3-data-analyst"],
      "env": {
        "HY3_API_KEY": "REPLACE_WITH_YOUR_HY3_API_KEY",
        "HY3_BASE_URL": "https://tokenhub.tencentmaas.com/v1",
        "HY3_MODEL": "hy3"
      }
    }
  }
}
```

重载 Cursor → MCP 面板里会出现 `hy3-data-analyst` 的工具。

### CodeBuddy / WorkBuddy

**项目级配置：** 把 [`configs/codebuddy.mcp.json`](configs/codebuddy.mcp.json) 放到项目根目录的
`.codebuddy/mcp.json`（或把其中 `mcpServers` 段粘进 CodeBuddy 的 MCP 设置）。它设置了
`HY3_DATA_DIR=${workspaceFolder}`，使服务器只能读取当前项目内的文件。

**CLI 添加命令**（按你的 CodeBuddy 版本调整）：

```bash
codebuddy mcp add hy3-data-analyst \
  --command uvx \
  --arg "--from" \
  --arg "git+https://github.com/Tencent-Hunyuan/Hy3.git@rhinobird2026#subdirectory=mcp" \
  --arg "hy3-data-analyst" \
  --env HY3_API_KEY=$HY3_API_KEY \
  --env HY3_BASE_URL=https://tokenhub.tencentmaas.com/v1 \
  --env HY3_MODEL=hy3
```

**可运行的 demo prompt**（连上后即可）：

> 加载 `examples/sample_sales.csv`，然后分析每月营收趋势以及各地区的 Top 产品。

这会触发 `load_dataset` → `analyze_data`，返回一段有据可依的分析。

> CodeBuddy 的确切配置路径和 CLI 参数因版本而异 —— 请对照你所装 CodeBuddy 的 MCP 文档核对；
> 上面 `mcpServers` 的 JSON 结构是通用标准。

### 其他客户端（Cline、Claude Desktop …）

任何走 stdio 的 MCP 客户端都可用 —— `command`、`args`、`env` 保持一致即可。Cline 就把
`mcpServers` 段加进它的 MCP 设置 JSON。

## 使用示例

连上后直接用自然语言对话，客户端会在底层调用这些工具：

**加载 + 精确数字（确定性，无需 Key）：**

```jsonc
load_dataset({ "path": "examples/sample_sales.csv" })
// → { "dataset_id": "sample_sales", "rows": 48, "columns": 9, "column_types": {...}, "sample_rows": [...] }

query_dataset({ "dataset_id": "sample_sales", "group_by": ["region"], "metric": "revenue", "agg": "sum" })
// → { "records": [ {"region": "North", "revenue": ...}, ... ] }
```

**有据可依的分析（Hy3）：**

```jsonc
analyze_data({
  "dataset_id": "sample_sales",
  "question": "每月营收如何变化？哪个产品/地区是主要驱动？"
})
// → 一段引用了逐月汇总与相关系数的书面分析
```

**图表建议（Hy3）：**

```jsonc
describe_chart({ "dataset_id": "sample_sales", "intent": "各地区的每月营收趋势" })
// → 图表说明 + 一段 ```json 里的 Vega-Lite v5 规范
```

## 验证是否可用

```bash
cd mcp

# 1) 确定性层的单元测试（无网络、无 Key）
uv run --extra test pytest        # 或：pytest

# 2) 用 Inspector 查看在线服务器并调用无需 Key 的工具
npx @modelcontextprotocol/inspector uvx --from . hy3-data-analyst
#   → 列出工具，调用 load_dataset / profile_dataset / query_dataset

# 3) 带真实 Key 的端到端
export HY3_API_KEY=YOUR_KEY
#   → 在 Inspector 里对 examples/sample_sales.csv 调用 analyze_data / describe_chart
```

随后在 **Cursor** 与 **CodeBuddy/WorkBuddy** 中加载本服务器并运行 demo prompt —— 录制脚本见
[`docs/demo.md`](docs/demo.md)。

## 演示

![demo](docs/demo.gif)

<!-- 按 docs/demo.md 录制，把 demo.gif 放到这里。 -->

## 安全说明

- Hy3 API Key 只从环境变量读取，不写入磁盘。
- 只有**紧凑的统计量**（外加少量样本行）会发送到 Hy3 端点，原始数据不外传。
- 设置 `HY3_DATA_DIR` 可把文件读取限制在单个目录内。
- `query_dataset` 只用白名单内的聚合/操作符 —— 不使用 `eval`/任意代码执行。

## 许可证

Apache-2.0，与上游 Hy3 仓库一致。
