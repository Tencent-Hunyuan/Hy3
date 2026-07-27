# Hy3 通用商业数据分析 MCP Server

这个 Server 读取本地 CSV/JSON，在本地计算可复核的商业指标，再把汇总结果交给 Hy3 做解释、提出行动建议和生成图表说明。原始明细不会直接发送给 Hy3。

## 能做什么

Server 对外提供 6 个工具：

| 工具 | 用途 |
| --- | --- |
| `inspect_dataset` | 读取 CSV/JSON，检查字段类型、缺失值、重复行和可分析字段 |
| `calculate_business_metrics` | 计算数量、占比、同比环比、趋势和波动性 |
| `analyze_segment_associations` | 计算两个分类字段之间的 TGI，并返回样本量与覆盖率 |
| `interpret_metrics_with_hy3` | 让 Hy3 区分事实、推断、限制和行动建议 |
| `describe_charts_with_hy3` | 让 Hy3 生成图表类型、坐标轴、排序、标注和无障碍说明 |
| `generate_business_report` | 从文件开始，一次完成指标、可选 TGI 和 Markdown 报告 |

支持四种统计口径：

- `count`：记录条数。
- `distinct_count`：某个业务对象的去重数量，如订单数、客户数。
- `sum`：金额、销量、时长等可加总数值。
- `average`：客单价、评分、处理时长等平均值。平均值不能直接计算分组占比，因此该项返回空值并说明原因。

## 指标定义

- 数量：按所选统计口径计算总体和分组结果。
- 占比：分组结果除以总体结果；平均值不计算占比。
- 环比：当前周期与紧邻上一周期相比。对比期缺失或为 0 时不强行给百分比。
- 同比：当前周期与去年同一周期相比。对比期缺失或为 0 时不强行给百分比。
- 趋势：对时间序列做线性拟合，返回方向、每期斜率和相对平均值的斜率。
- 波动性：时间序列样本标准差除以平均值，即变异系数。
- TGI：`P(类别 | 人群) / P(类别) × 100`。100 表示与总体一致，大于 100 表示该组合在相应人群中更集中。它只说明关联，不能证明因果，也不能代替业务规模。数据已经按维度汇总时，可通过 `weight_column` 指定数量列进行加权计算，不需要展开成逐条明细。

## 安装

要求 Python 3.10 或更高版本。

```bash
cd /path/to/Hy3/mcp-data-analysis
chmod +x scripts/install.sh scripts/run.sh
./scripts/install.sh
```

安装后可执行文件位于：

```text
.venv/bin/hy3-data-analysis-mcp
```

## 配置 Hy3 和数据目录

```bash
cp .env.example .env.local
```

编辑 `.env.local`：

```dotenv
HY3_API_KEY=你的_TokenHub_API_Key
HY3_API_BASE=https://tokenhub.tencentmaas.com/v1
HY3_MODEL=hy3
HY3_DRY_RUN=0
DATA_ANALYSIS_ALLOWED_ROOTS=/绝对路径/业务数据:/绝对路径/另一个数据目录
```

`.env.local` 和 `.hy3.token` 已被仓库忽略，不会提交。不要把密钥写进客户端配置、示例代码或 Git。

如果只想检查工具调用而不消耗模型额度：

```dotenv
HY3_DRY_RUN=1
HY3_API_KEY=EMPTY
```

数据文件必须位于 `DATA_ANALYSIS_ALLOWED_ROOTS` 内。默认最多读取 20 MB、10 万行；JSON 必须是对象数组，或 `{ "records": [...] }`。

## 接入 Cursor

1. 复制 `configs/cursor.project.mcp.json` 的内容到项目的 `.cursor/mcp.json`。
2. 把 `command` 改为本机 `scripts/run.sh` 的绝对路径。
3. 重启 MCP Server，确认出现 6 个工具。

配置示例：

```json
{
  "mcpServers": {
    "hy3-data-analysis": {
      "command": "/absolute/path/to/Hy3/mcp-data-analysis/scripts/run.sh",
      "args": [],
      "env": {
        "DATA_ANALYSIS_ENV_FILE": "/absolute/path/to/Hy3/mcp-data-analysis/.env.local"
      }
    }
  }
}
```

## 接入 CodeBuddy

在 Hy3 仓库根目录创建或更新项目级 `.mcp.json`：

```json
{
  "mcpServers": {
    "hy3-data-analysis": {
      "type": "stdio",
      "command": "./mcp-data-analysis/scripts/run.sh",
      "args": [],
      "env": {
        "DATA_ANALYSIS_ENV_FILE": "./mcp-data-analysis/.env.local"
      },
      "description": "Hy3 通用商业数据分析"
    }
  }
}
```

打开该项目后刷新 MCP 列表，确认 `hy3-data-analysis` 已启用并显示 6 个工具。

## 客户端演示

公开演示使用 `examples/sample_business_aggregates.csv`。它与真实匿名聚合 CSV 使用相同字段和调用参数，但所有数字均为合成数据。

在 CodeBuddy 或 Cursor 中直接输入这一句话即可：

```text
请用 hy3-data-analysis 完整分析 mcp-data-analysis/examples/sample_business_aggregates.csv，自动识别字段，依次完成数据检查、核心商业指标、TGI、Hy3 解读和图表建议，最后生成中文分析报告。全过程必须实际调用 MCP 工具。
```

已完成两个客户端的实际调用录屏：

- [观看 CodeBuddy 演示视频](docs/demo/codebuddy-demo.mp4)
- [观看 Cursor 演示视频](docs/demo/cursor-demo.mp4)
- [查看演示说明与复现步骤](docs/demo/README.md)

两个视频都展示了 6 个工具依次成功运行，并返回数据检查、数量与占比、同比环比、趋势、波动性、TGI、Hy3 解读、图表建议和最终报告；Cursor 视频还展示了 Canvas 可视化结果。

如需手动指定每一步，可使用下面的分步调用：

```text
先调用 inspect_dataset 读取 examples/sample_sales.csv，不返回原始样本值。
然后对返回的 dataset_id 调用 calculate_business_metrics：
aggregation=sum，measure_column=revenue，group_by=region,channel，
date_column=order_date，frequency=month。
再调用 analyze_segment_associations：
dimension_a=region，dimension_b=product，entity_column=order_id，min_cell_count=2。
最后把结果交给 interpret_metrics_with_hy3 和 describe_charts_with_hy3。
```

## 本地验证

运行全部单元测试：

```bash
.venv/bin/python -m unittest discover -s tests -v
```

运行 MCP 协议测试：

```bash
.venv/bin/python examples/protocol_smoke_test.py
```

运行逐步演示。默认使用 dry-run；如 `.env.local` 已配置真实 Hy3，可先加载环境变量并将 `HY3_DRY_RUN=0`：

```bash
.venv/bin/python examples/demo_workflow.py
```

## 隐私和边界

- Server 只读取明确允许目录中的 CSV/JSON，不访问数据库，也不执行任意查询。
- 原始记录只保存在当前进程内；Hy3 接收的是字段概况和聚合指标。
- `include_sample_values=true` 会在本地工具结果中显示少量原始值，涉及敏感数据时不要开启。
- 已聚合数据可以把数量字段传给 TGI 的 `weight_column`；它与逐条数据使用的 `entity_column` 不能同时设置。
- 筛选只支持明确的相等条件，避免把自由 SQL 暴露给客户端。
- 同比环比在对比期缺失或为 0 时返回“不可比较”，不会伪造增长率。
- TGI 同时返回样本量、总体基线和覆盖率，低样本结果应谨慎使用。

## 项目结构

```text
mcp-data-analysis/
├── configs/                 # Cursor 和 CodeBuddy 配置示例
├── docs/                    # 演示视频、复现说明和要求检查清单
├── examples/                # 合成数据、演示和协议测试
├── scripts/                 # 一键安装与启动
├── src/                     # Server、数据读取、指标和 Hy3 调用
├── tests/                   # 公式、边界和流程测试
├── .env.example
├── README.md
└── README_CN.md
```
