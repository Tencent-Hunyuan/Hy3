# Hy3 ReproScope MCP Server

Hy3 ReproScope 是一个面向科研论文复现审计的本地 stdio MCP Server。它将 Hy3 的语义推理能力与确定性的文档
解析、指标计算、证据校验、固定量表评分、Claim-Evidence-Result Graph 和 Markdown 报告生成结合起来，用于综合
评价论文实验结果的可复现性与实验设置的严谨度。

本项目用于腾讯犀牛鸟 2026「Build an MCP Server powered by Hy3」实战 Issue。

English documentation: [README.md](README.md)

## 核心流程

```mermaid
flowchart LR
    A[论文 PDF 或文本] --> B[本地证据 Loader]
    C[CSV、JSON 或日志] --> B
    B --> D[Hy3 主张提取与语义分析]
    D --> E[本地证据定位校验]
    D --> F[本地指标差异计算]
    E --> G[固定六维可靠性量表]
    F --> G
    G --> H[Claim-Evidence-Result Graph]
    H --> I[确定性 Markdown 报告]
```

| MCP Tool | 功能 | 是否调用 Hy3 |
| --- | --- | --- |
| `reproscope_extract_claims` | 提取论文主张、实验设置、指标、基线、消融实验和缺失信息 | 是 |
| `reproscope_compare_results` | 将论文指标映射到复现数据列，并解释结果与设置差异 | 是 |
| `reproscope_score_paper` | 按固定量表评价论文可靠性和实验严谨度 | 是 |
| `reproscope_build_evidence_graph` | 从前三个分析工件构建并校验证据图 | 否 |
| `reproscope_render_report` | 将通过校验的工件生成为 Markdown 审计报告 | 否 |

每条 Hy3 引用都必须包含 Loader 生成的准确 `source_id` 和行号/页码 `locator`。不存在的来源或定位符会被 Server
删除并记录警告；通过校验的引用会补充完整来源路径、内容哈希和精确位置。对于 CSV 和表格型 JSON/JSONL 复现结果，
均值、样本标准差、样本数、绝对差和相对差全部由 Python 计算；最终加权总分同样由本地代码计算，不直接采信模型生成的
汇总数字。

每个分析工件都会保存完整来源清单。复用上游工件时，只有其 SHA-256 来源哈希与本次输入文件一致才会被接受；报告生成
也会拒绝来自不同论文或不同复现实验的主张、对比和评分工件。

证据图连接 Claim、实验设置、论文报告值、本地计算的复现值、来源工件、证据缺口和评估结论。图关系、来源引用、
上游 run ID 和覆盖率指标均由本地代码校验；图中的 inferred 或 speculative 内容不会因此变成 observed 事实。

绝对相对差使用固定阈值分级：不超过 `0.5%` 为 `none`，不超过 `2%` 为 `minor`，不超过 `5%` 为 `material`，
更大差异为 `critical`。报告同时保留有符号差值和指标方向，避免把所有数值下降简单解释为相同的科学影响。

## 安装

要求 Python 3.11 或更高版本。

从当前仓库安装：

```bash
cd mcp_servers/reproscope
python -m venv .venv
# Windows
.venv\Scripts\python -m pip install -e ".[dev]"
# Linux/macOS
.venv/bin/python -m pip install -e ".[dev]"
```

包发布后可一键安装：

```bash
python -m pip install hy3-reproscope-mcp
```

stdio Server 启动方式：

```bash
hy3-reproscope-mcp
python -m hy3_reproscope_mcp
```

stdout 专用于 MCP 消息，因此启动时不会输出 banner 或普通日志。

## 腾讯云 TokenHub 配置

ReproScope 通过 OpenAI-compatible Chat Completions 接口调用 Hy3。腾讯云 TokenHub 推荐配置如下：

```dotenv
HY3_API_PROVIDER=tokenhub
HY3_BASE_URL=https://tokenhub.tencentmaas.com/v1
HY3_API_KEY=替换为本机私有密钥
HY3_MODEL=hy3-preview
HY3_REASONING_EFFORT=high
HY3_MAX_TOKENS=16000
```

不同服务对应不同 Base URL：

| 服务 | Base URL |
| --- | --- |
| TokenHub 广州站 | `https://tokenhub.tencentmaas.com/v1` |
| TokenHub 国际站新加坡地域 | `https://tokenhub-intl.tencentmaas.com/v1` |
| Token Plan | `https://api.lkeap.cloud.tencent.com/plan/v3` |

模型和地址必须与账号实际开通的服务一致。TokenHub 文档列出的模型包括 `hy3` 和 `hy3-preview`，具体可用性以账号
控制台为准，详见[腾讯云 Hy3 API 文档](https://cloud.tencent.com/document/product/1823/132252)。

`HY3_API_PROVIDER=auto` 会按域名识别 TokenHub。TokenHub 的 `reasoning_effort` 位于请求顶层；本地自部署接口则
使用 `chat_template_kwargs.reasoning_effort`。当配置为 `no_think` 时，TokenHub 请求会省略该字段。

## 环境变量

Server 只读取父进程或 MCP Client 注入的环境变量，不会自动加载 `.env` 文件。

| 环境变量 | 默认值 | 用途 |
| --- | --- | --- |
| `HY3_BASE_URL` | `http://127.0.0.1:8000/v1` | OpenAI-compatible API 地址 |
| `HY3_API_KEY` | 无 | API Key；无鉴权本地服务也应显式设置为 `EMPTY` |
| `HY3_MODEL` | `hy3` | 模型名称 |
| `HY3_API_PROVIDER` | `auto` | `auto`、`tokenhub` 或 `self_hosted` |
| `HY3_REASONING_EFFORT` | `high` | `no_think`、`low` 或 `high` |
| `HY3_MAX_TOKENS` | `16000` | 最大输出 Token 数 |
| `HY3_TEMPERATURE` | `0.9` | temperature |
| `HY3_TOP_P` | `1.0` | top_p |
| `HY3_TIMEOUT_SECONDS` | `120` | 请求超时秒数 |
| `HY3_MAX_RETRIES` | `2` | OpenAI SDK 重试次数 |
| `REPROSCOPE_ALLOWED_ROOTS` | 当前目录 | 允许读取的目录；Windows 使用 `;`、Linux/macOS 使用 `:` 分隔多目录 |
| `REPROSCOPE_WORKSPACE` | `.hy3-reproscope` | JSON 和 Markdown 工件目录 |
| `REPROSCOPE_MAX_FILE_MB` | `50` | 单文件大小上限 |
| `REPROSCOPE_MAX_SOURCE_CHARS` | `24000` | 单个来源进入 Prompt 的字符数上限 |
| `REPROSCOPE_MAX_TOTAL_CHARS` | `120000` | 单次调用全部来源的字符数上限 |

支持 PDF、Markdown、UTF-8 文本、CSV、JSON、JSONL、YAML 和日志文件。纯扫描 PDF 会返回明确的 OCR 提示。

## MCP 客户端配置

仓库中的 [.mcp.json](.mcp.json) 是可复制的项目级配置示例。先在客户端使用的 Python 环境中安装本包，再将
`mcpServers` 对象粘贴到客户端私有配置，并替换接口地址、密钥和允许读取的目录。

Windows 下建议直接使用虚拟环境 Python 的绝对路径：

```json
{
  "command": "C:/项目绝对路径/mcp_servers/reproscope/.venv/Scripts/python.exe",
  "args": ["-m", "hy3_reproscope_mcp"]
}
```

这可以避免 GUI 客户端的 `PATH` 中找不到 `hy3-reproscope-mcp`，进而出现 `MCP error -32000: Connection closed`
的问题。

### CodeBuddy / WorkBuddy

1. 打开 Settings，进入 MCP 配置并添加项目级 Server。
2. 粘贴 `.mcp.json` 中的 `hy3-reproscope` 配置。
3. 真实 `HY3_API_KEY` 只写在客户端私有配置中，不要写入仓库文件。
4. Windows 下将 `command` 和 `REPROSCOPE_ALLOWED_ROOTS` 替换为绝对路径。
5. 点击 **Try to Run**；在调用 API 前应能发现 5 个 ReproScope Tool。

WorkBuddy 使用同样的标准 `mcpServers` stdio 配置。

### Cursor / Cline

Cursor 可将同一个对象保存到 `.cursor/mcp.json`；Cline 可粘贴到 MCP Settings JSON。修改解释器或环境变量后需
重启客户端。双客户端验收步骤见 [docs/ACCEPTANCE.md](docs/ACCEPTANCE.md)。

## 完整 Demo

`examples/` 提供了不对应真实论文的合成材料。将 `REPROSCOPE_ALLOWED_ROOTS` 设置为本包目录，然后依次调用：

```text
调用 reproscope_extract_claims：
paper_paths=["examples/sample_paper.md"]，
focus="主要指标、基线、消融实验和阻碍复现的缺失信息"。
```

```text
调用 reproscope_compare_results：
paper_paths=["examples/sample_paper.md"]，
reproduction_paths=["examples/sample_results.csv", "examples/sample_train.log"]，
metric_hints=["accuracy", "latency_ms"]。
```

```text
用相同材料调用 reproscope_score_paper，同时将前两步返回的 extract_claims.json 和 compare_results.json 分别作为
claims_artifact_path 与 comparison_artifact_path，设置：
rubric_focus=["基线公平性", "统计报告", "实现透明度"]。
```

记录前三次返回的 `artifacts[0].relative_path`，然后调用：

```text
调用 reproscope_build_evidence_graph，传入 extract_claims、compare_results 和 reliability_score 的工件路径。
```

最后调用：

```text
调用 reproscope_render_report，传入 extract_claims、compare_results 和 reliability_score 的工件路径，
可选传入上一步返回的 evidence_graph.json 作为 evidence_graph_artifact_path，
title="Synthetic Reproduction Study Reliability Audit"。
```

最终报告位于 `.hy3-reproscope/report_<id>/reproscope_report.md`。录屏流程见
[docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md)。

## 固定可靠性量表

| 维度 | 权重 |
| --- | ---: |
| 复现结果一致性 | 30% |
| 实验设置透明度 | 20% |
| 基线公平性 | 15% |
| 消融实验质量 | 15% |
| 统计报告质量 | 10% |
| 数据与实现可获得性 | 10% |

`rubric_focus` 只影响解释侧重点，不改变权重。证据不足的维度会标记为 `insufficient_evidence`，并从加权均值中排除，
而不是按 0 分处理；`rubric_coverage` 表示固定量表中实际完成评分的权重，低于 `0.5` 时不生成总分。没有独立复现材料
时，评价范围会标记为 `paper_only`，复现结果一致性维度不评分，结论置信度上限为 `0.5`，最终等级不能为 `strong`。

## 开发验证

```bash
ruff check src tests
ruff format --check src tests
pytest
python -m build
```

仓库中的 `.github/workflows/reproscope-ci.yml` 会在 Python 3.11、3.12 和 3.13 上执行 lint、格式检查、测试与
打包；Python 3.13 任务还会在隔离环境中安装构建出的 wheel。CI 不使用 Hy3 密钥，也不能替代
`docs/ACCEPTANCE.md` 中要求的真实 API 与双客户端验证。

测试覆盖配置、TokenHub/自部署请求结构、安全路径、文件 Loader、证据定位与血缘、严格数据模型、CSV/JSON/JSONL
确定性指标、证据不足感知评分、证据图校验、Markdown 报告、内存 MCP 初始化和真实 stdio 子进程初始化。

当前代码的 TokenHub 五工具完整流程脱敏记录见
[docs/LIVE_VALIDATION_CN.md](docs/LIVE_VALIDATION_CN.md)。第二个 GUI 客户端验证和最终 Demo 录制仍是
Ready PR 前的独立验收项。

## 安全与评价边界

- 输入文件必须位于 `REPROSCOPE_ALLOWED_ROOTS` 下；报告输入必须位于 `REPROSCOPE_WORKSPACE` 下。
- 论文、数据和日志内容一律视为不可信证据数据，不会被当作系统指令执行。
- 来源片段和确定性摘要会发送给配置的 Hy3 API。远程调用前应确认论文与实验数据不涉密，并接受服务的数据策略。
- Hy3 输出必须通过严格 Pydantic Schema 校验；无效 JSON 最多触发一次有限修复请求。
- 评分衡量当前材料对复现可靠性和实验严谨度的支持程度，不判定论文真伪、学术不端、创新性或录用价值。

## 许可证

Apache License 2.0，详见 [LICENSE](LICENSE)。
