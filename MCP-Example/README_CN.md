# Hy3 Population Insight MCP Server

这是一个可安装的本地 MCP Server，面向中国分地区人口数据提供查询、比较和趋势
分析能力。Server 使用 stdio 传输，可接入 CodeBuddy、WorkBuddy、Cursor、Cline
等支持 MCP 的客户端。

数值事实由本地程序计算，Hy3 只负责解释、归纳和生成结论，因此不会让模型直接
猜测或计算关键数值。

## 功能

- 发现数据集、指标、地区、年份和统计口径；
- 查询标准化人口记录；
- 对多个地区进行同年指标比较；
- 分析单个地区的人口指标趋势；
- 返回 Hy3 分析、缺失年份、数据来源和图表描述；
- 本地查询不需要 API Key；
- 分析工具通过环境变量调用 Hy3 API。

## 环境要求

- Python 3.10 或更高版本；
- 推荐使用 uv；
- 可访问 Hy3 OpenAI-compatible API；
- MCP 客户端：CodeBuddy、Cursor 或其他支持 stdio 的客户端。

## 一键安装

在仓库根目录执行：

    cd MCP-Example
    Copy-Item .env.example .env

编辑 .env，填入真实 HY3_API_KEY，然后执行：

    uv tool install .
    hy3-population-mcp

不安装到全局工具目录时，可以使用：

    uv run hy3-population-mcp

如果使用源码中的 Python 环境，也可以运行：

    python -m hy3_population_mcp

## 环境变量

    HY3_API_KEY=你的真实 API Key
    HY3_BASE_URL=https://tokenhub.tencentmaas.com/v1
    HY3_MODEL=hy3
    HY3_REASONING_EFFORT=high
    HY3_TIMEOUT_SECONDS=120
    HY3_MAX_RETRIES=3

其中 HY3_API_KEY 只对两个 Hy3 分析工具必填：

- compare_population_regions
- analyze_population_trend

list_population_datasets 和 query_population_data 不需要 API Key。

不要将 .env、真实 .mcp.json 或 API Key 提交到 Git。

## MCP 客户端配置

### CodeBuddy

将 examples/codebuddy.mcp.json 复制为项目根目录的 .mcp.json，将
replace-with-your-key 替换为真实 Key。

如果 .mcp.json 位于仓库根目录，配置中的启动参数为：

    uv run --directory ./MCP-Example hy3-population-mcp

也可以通过 CLI 添加：

    codebuddy mcp add-json --scope project hy3-population '{"type":"stdio","command":"uv","args":["run","--directory","./MCP-Example","hy3-population-mcp"],"env":{"HY3_API_KEY":"replace-with-your-key","HY3_MODEL":"hy3"}}'

CodeBuddy 添加后，在 MCP 设置页确认 hy3-population 状态为可用。

### Cursor

将 examples/cursor.mcp.json 复制到项目根目录的 .cursor/mcp.json，替换 API
Key 占位符，然后重新打开项目或刷新 MCP 配置。

如果配置文件位于 MCP-Example 目录内，把 --directory 的值改为 .。

## 四个工具

### list_population_datasets

发现可用地区、指标、指标单位、可用年份、缺失年份、数据来源和统计口径。
不需要 API Key。

### query_population_data

按地区、指标、年份和 series_type 筛选标准化数据，返回记录、单位、来源文件、
缺失年份和截断状态。

### compare_population_regions

比较多个地区在同一年的指标。本地先计算排名、最大值、最小值和差值，然后由
Hy3 生成解释。

### analyze_population_trend

分析一个地区在时间区间内的指标趋势，返回起止值、绝对变化、相对变化、年度
变化、图表 JSON 和 Hy3 结论。

## 可复制 Demo

完整 Demo 位于 examples/demo-prompts.md。

发现数据：

    我想了解当前人口数据中有哪些可用的人口指标、地区、年份和统计口径，请先帮我查一下。

查询数据：

    查询 2021—2024 年北京和广东的出生率、死亡率和自然增长率，使用 yearbook_snapshot 口径。

区域比较：

    对比 2024 年北京、广东、黑龙江和四川的出生率、死亡率、自然增长率，说明各地人口自然增长压力。

趋势分析：

    分析 2015—2024 年广东城镇人口比重变化，概括趋势、最大年度变化，并给出图表描述。

## 数据说明

当前数据位于 data/population/：

- 城镇人口比重：2015—2024；
- 详细人口指标：2017—2019、2021—2024；
- 详细指标缺失 2020 年；
- 加载器兼容 UTF-8 BOM 与 GB18030；
- 城镇化率保留 urbanization_revised_series 和 yearbook_snapshot 两套口径；
- Server 不会自动插值或覆盖原始 CSV。

## 测试

使用 uv：

    uv sync --dev
    uv run pytest -q

使用现有 Python 环境：

    python -m pytest -q -p no:cacheprovider

测试覆盖 CSV 规范化、参数边界、Hy3 Mock 请求、MCP 工具 schema，以及
MCP stdio initialize、tools/list 和 tools/call。

## 故障排查

检查 API Key 是否被读取：

    python -c "from hy3_population_mcp.settings import Hy3Settings; print(bool(Hy3Settings().api_key))"

如果客户端无法启动 Server，检查 uv 是否在 PATH、--directory 是否指向
MCP-Example、配置中的 command 是否为 uv，并尝试使用绝对路径。

详细人口指标没有 2020 年，Server 会返回 missing_years: [2020]，不会自行插值。

## 许可证

Apache-2.0，详见仓库根目录 License 文件。

实现细节见 IMPLEMENTATION_PLAN.md。

## CodeBuddy / WorkBuddy 项目级配置与可运行 Demo

将 `examples/codebuddy.mcp.json` 或 `examples/workbuddy.mcp.json` 复制为客户端项目根目录的 `.mcp.json`，并将 `HY3_API_KEY` 替换为真实密钥。配置已经包含 MCP Server 启动命令、`HY3_MODEL` 和 `HY3_REASONING_EFFORT` 等必要环境变量。也可以使用 CodeBuddy CLI：

```bash
codebuddy mcp add-json --scope project hy3-population '{"type":"stdio","command":"uv","args":["run","--directory","./MCP-Example","hy3-population-mcp"],"env":{"HY3_API_KEY":"replace-with-your-key","HY3_MODEL":"hy3","HY3_REASONING_EFFORT":"high"}}'
```

连接成功后，在 CodeBuddy 或 WorkBuddy 中运行以下工具调用 Demo：

```text
请分析广东省 2015—2024 年城镇人口比重的变化趋势，返回趋势摘要、起止值、最大年度变化和缺失年份。请使用已连接的人口数据能力完成分析。
```

无需 API Key 的本地连通性 Demo：

```text
我想了解当前人口数据中有哪些可用地区、指标和年份，请先帮我查一下。
```

如果 Windows 客户端提示找不到 `uv`，将配置中的 `command` 改为 `uv.exe` 的绝对路径，并将 `--directory` 改为 `D:\\003project\\Hy3\\MCP-Example`。完整验收记录模板见 `examples/verification/README.md`。
