# Hy3 Population Insight MCP Server

An installable local MCP server that exposes Chinese population data tools and uses Hy3 for
interpretation. It runs over stdio and works with MCP clients such as CodeBuddy and Cursor.

## Features

- Four MCP tools for discovery, querying, regional comparison, and trend analysis.
- Deterministic local calculations for all numeric facts.
- Hy3-generated interpretation, caveats, and chart descriptions.
- Bundled population CSV data with source, unit, and missing-year metadata.
- No API key required for local discovery and querying.

## Quick start

Requirements: Python 3.10+ and uv.

    cd MCP-Example
    Copy-Item .env.example .env
    # Edit .env and set HY3_API_KEY for Hy3 analysis tools.
    uv tool install .
    hy3-population-mcp

For a repository checkout without installing a tool:

    uv run hy3-population-mcp

The `uv tool install .` command is the one-click installation path: it builds the
package, installs the `hy3-population-mcp` executable, and includes the bundled CSV
data. After installation, an MCP client can start the server without opening this
repository. If `hy3-population-mcp` is not found on Windows, add
`%USERPROFILE%\\.local\\bin` to PATH or use the absolute `uv.exe` path in the client
configuration.

## MCP client configuration

Copy `examples/codebuddy.mcp.json` (or `examples/workbuddy.mcp.json`) into the
project-level `.mcp.json` used by CodeBuddy/WorkBuddy, or copy
`examples/cursor.mcp.json` into `.cursor/mcp.json`. Replace the API key placeholder.
The configuration contains the stdio startup command and all required environment
variables. When the configuration is located inside MCP-Example rather than the
repository root, change the `--directory` value from `./MCP-Example` to `.`. On
Windows, an absolute `uv.exe` and `--directory` path may be used if the client does
not inherit your PATH.

CodeBuddy CLI:

    codebuddy mcp add-json --scope project hy3-population '{"type":"stdio","command":"uv","args":["run","--directory","./MCP-Example","hy3-population-mcp"],"env":{"HY3_API_KEY":"replace-with-your-key","HY3_MODEL":"hy3"}}'

WorkBuddy can import the same JSON through its project MCP settings (or use its
equivalent “add JSON MCP server” command). The project-level scope keeps this server
enabled only for the selected workspace.

## Runnable client demo

After the client reports `hy3-population` as connected, paste this prompt into
CodeBuddy or WorkBuddy:

    请分析广东省 2015—2024 年城镇人口比重的变化趋势，返回趋势摘要、起止值、
    最大年度变化和缺失年份。请使用已连接的人口数据能力完成分析。

For a key-free smoke test, use:

    我想了解当前人口数据中有哪些可用地区、指标和年份，请先帮我查一下。

The first prompt exercises the Hy3 API path and requires `HY3_API_KEY`; the second
exercises the local MCP path and does not require a key. The complete set of
copyable prompts is in `examples/demo-prompts.md`.

## Tools

| Tool | Purpose | Hy3 |
|---|---|---|
| list_population_datasets | List regions, metrics, years, and data notes | No |
| query_population_data | Filter canonical records and return provenance | No |
| compare_population_regions | Compare regions for one year | Yes |
| analyze_population_trend | Analyze a regional time trend and chart data | Yes |

See examples/demo-prompts.md for copyable prompts.

## Hy3 configuration

    HY3_API_KEY=your-key
    HY3_BASE_URL=https://tokenhub.tencentmaas.com/v1
    HY3_MODEL=hy3
    HY3_REASONING_EFFORT=high

The key must come from the environment or a local .env file. Never commit .env,
.mcp.json, or a real API key.

## Development and tests

    uv sync --dev
    uv run pytest -q

Without uv, use an installed Python 3.10+ environment:

    python -m pytest -q -p no:cacheprovider

The test suite covers CSV normalization, input validation, Hy3 request mocking, MCP schemas,
and stdio initialize/list/call protocol smoke tests.

## Data notes

- Detailed yearbook metrics cover 2017–2019 and 2021–2024; 2020 is missing.
- Urban share preserves both the revised continuous series and yearbook snapshots.
- The server reports source files, units, missing years, and data notes with results.
- It never interpolates missing observations.

## License

Apache-2.0. See the repository license for details.

See README_CN.md for the Chinese guide and IMPLEMENTATION_PLAN.md for the implementation plan.
