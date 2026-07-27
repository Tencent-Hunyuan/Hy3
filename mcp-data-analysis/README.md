# Hy3 Business Data Analysis MCP Server

This local stdio MCP server reads CSV/JSON files, computes reproducible business metrics, and asks Hy3 to interpret the aggregates and describe suitable charts. Raw records are not sent to Hy3.

## Tools

1. `inspect_dataset`: load a permitted CSV/JSON file and profile its schema and quality.
2. `calculate_business_metrics`: calculate quantity, share, period/year change, trend, and volatility.
3. `analyze_segment_associations`: calculate TGI with baselines, sample sizes, and coverage.
4. `interpret_metrics_with_hy3`: turn computed metrics into facts, inferences, limitations, and actions.
5. `describe_charts_with_hy3`: produce chart specifications and accessible descriptions.
6. `generate_business_report`: run the complete workflow and return a Markdown report.

Supported aggregations are row count, distinct entity count, sum, and average.

## Install

Python 3.10 or newer is required.

```bash
cd /path/to/Hy3/mcp-data-analysis
chmod +x scripts/install.sh scripts/run.sh
./scripts/install.sh
cp .env.example .env.local
```

Set `HY3_API_KEY` and one or more absolute data roots in `.env.local`:

```dotenv
HY3_API_KEY=your_TokenHub_key
HY3_API_BASE=https://tokenhub.tencentmaas.com/v1
HY3_MODEL=hy3
HY3_DRY_RUN=0
DATA_ANALYSIS_ALLOWED_ROOTS=/absolute/path/to/data
```

Secrets stay in environment variables or ignored local files. To test without calling Hy3, set `HY3_DRY_RUN=1` and `HY3_API_KEY=EMPTY`.

## MCP clients

Cursor project configuration:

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

CodeBuddy project configuration from the Hy3 repository root:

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
      "description": "Hy3 business data analysis for CSV and JSON"
    }
  }
}
```

Ready-to-edit examples are in `configs/`. See [README_CN.md](README_CN.md) for a complete Chinese setup and demo tutorial.

## Client demos

From the Hy3 repository root, use this single prompt:

```text
请用 hy3-data-analysis 完整分析 mcp-data-analysis/examples/sample_business_aggregates.csv，自动识别字段，依次完成数据检查、核心商业指标、TGI、Hy3 解读和图表建议，最后生成中文分析报告。全过程必须实际调用 MCP 工具。
```

- [CodeBuddy demo video](docs/demo/codebuddy-demo.mp4)
- [Cursor demo video](docs/demo/cursor-demo.mp4)
- [Demo evidence and reproduction steps](docs/demo/README.md)

## Verify

```bash
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python examples/protocol_smoke_test.py
.venv/bin/python examples/demo_workflow.py
```

The sample files are synthetic. Input files must be under `DATA_ANALYSIS_ALLOWED_ROOTS`; the default limits are 20 MB and 100,000 rows.

For public recordings, use `examples/sample_business_aggregates.csv`. It has the same aggregate schema and weighted-TGI workflow as the private validation data, but contains only synthetic figures.

## Metric safeguards

- Missing additive periods are zero-filled; missing averages remain null.
- Missing or zero comparison periods do not produce a misleading change percentage.
- Volatility uses sample coefficient of variation.
- TGI is reported as association, not causality, and includes sample size and baseline. Aggregated datasets can use `weight_column` instead of expanding individual records.
- Hy3 is instructed not to recalculate or invent figures.

Licensed under Apache-2.0.
