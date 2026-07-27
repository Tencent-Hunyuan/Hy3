# 客户端演示与复现

## CodeBuddy 演示

- 客户端：CodeBuddy
- 视频：[codebuddy-demo.mp4](codebuddy-demo.mp4)
- 数据：`examples/sample_business_aggregates.csv`

视频中可以看到：

1. CodeBuddy 识别 `hy3-data-analysis`。
2. 实际调用 `inspect_dataset`、`calculate_business_metrics`、`analyze_segment_associations`、`interpret_metrics_with_hy3`、`describe_charts_with_hy3` 和 `generate_business_report`。
3. 六个调用均显示成功。
4. 最终返回中文报告，包括数量、占比、同比环比、趋势、波动性、TGI、Hy3 解读和图表建议。

## Cursor 演示

- 客户端：Cursor
- 视频：[cursor-demo.mp4](cursor-demo.mp4)
- 数据：`examples/sample_business_aggregates.csv`

视频中可以看到：

1. Cursor 项目设置中启用了 `hy3-data-analysis-project`，并识别全部 6 个工具。
2. 实际调用 `inspect_dataset`、`calculate_business_metrics`、`analyze_segment_associations`、`interpret_metrics_with_hy3`、`describe_charts_with_hy3` 和 `generate_business_report`。
3. 工具返回数据检查、核心指标、TGI、Hy3 解读、图表建议和中文报告。
4. 最终在 Cursor Canvas 中展示趋势图、TGI 表格和完整分析结果。

## CodeBuddy 复现步骤

在 Hy3 仓库根目录执行：

```bash
./mcp-data-analysis/scripts/install.sh
cp mcp-data-analysis/.env.example mcp-data-analysis/.env.local
```

在 `.env.local` 中设置 `HY3_API_KEY`，并保留示例目录为允许读取的数据目录：

```dotenv
HY3_API_KEY=你的_TokenHub_API_Key
HY3_API_BASE=https://tokenhub.tencentmaas.com/v1
HY3_MODEL=hy3
HY3_DRY_RUN=0
DATA_ANALYSIS_ALLOWED_ROOTS=/absolute/path/to/Hy3/mcp-data-analysis/examples
```

项目根目录的 `.mcp.json` 使用本地 stdio 启动：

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

在 CodeBuddy 中刷新 MCP 列表，然后输入：

```text
请用 hy3-data-analysis 完整分析 mcp-data-analysis/examples/sample_business_aggregates.csv，自动识别字段，依次完成数据检查、核心商业指标、TGI、Hy3 解读和图表建议，最后生成中文分析报告。全过程必须实际调用 MCP 工具。
```

配置中没有密钥；密钥只存放在被 Git 忽略的 `.env.local`。

## Cursor 复现步骤

1. 使用仓库根目录的 `.cursor/mcp.json`，或将 `configs/cursor.project.mcp.json` 填入 Cursor 项目配置。
2. 在 `Cursor Settings → Tools & MCP` 中启用项目 Server，确认出现 6 个工具。
3. 新建 Agent 对话并使用与 CodeBuddy 相同的演示提示词。
4. 确认对话中显示 MCP 工具调用卡片，而不是通过终端直接执行项目代码。
