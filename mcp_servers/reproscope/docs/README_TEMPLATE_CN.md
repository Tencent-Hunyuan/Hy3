# Hy3 ReproScope

> 历史文档：本文件是 0.5.0 阶段的 README 改写草稿，仅保留写作决策和历史验收语境。当前 0.15.0/Schema 1.21
> 状态以仓库根 `README.md`、`README_CN.md`、`CURRENT_PROJECT_PLAN_CN.md` 和
> `TAKEOVER_AND_COMPLETION_PLAN_CN.md` 为准，不应直接使用本模板替换当前 README。

Hy3 ReproScope 是一个基于 MCP 和 Hy3 的论文复现实验证据审计 Server。

它使用 Hy3 提取论文主张、复杂实验设置和指标语义，再由 Python 对本地实验结果执行确定性统计、常见设置核对、
差异计算、证据验证、固定量表聚合和 Markdown 报告生成。

该项目的目标不是自动判断论文真假，而是将论文、结果和日志组织成可追溯、可复核，并且能够在证据不足时拒绝下结论的
审计流程。当前版本主要支持论文实验复现分析，尚不执行或自动复现第三方代码。

> 当前版本：`0.5.0`
> 传输方式：本地 stdio
> 项目状态：Alpha
> 当前验收边界：0.5.0 自动测试、打包、真实 TokenHub 五工具流程和双客户端实际调用已验证；CodeBuddy 持久化证据和 Demo GIF 待完成。

## 1. 项目背景

本项目用于腾讯犀牛鸟 2026 “Build an MCP Server powered by Hy3”实战 Issue。目标是提供一个遵循 MCP 协议、
可由主流 MCP Client 直接启动的 Python 包，并通过 Hy3 完成科研复现实验中的语义分析。

目标 PR：

```text
Cetaceos/Hy3:feat/hy3-reproscope-mcp
    -> Tencent-Hunyuan/Hy3:rhinobird2026
```

## 2. 项目解决的问题

论文中的实验主张、本地复现结果和运行日志通常分散在不同文件中。单纯让大模型自由阅读这些材料，容易出现数值重算
不稳定、来源混淆、证据不足仍给出结论等问题。

ReproScope 将流程拆成两类职责：

- Hy3：理解 Claim、复杂实验设置、指标含义、差异原因和风险。
- Python：校验路径和来源、重算指标、核对常见实验设置、验证引用、聚合评分、校验 lineage、构建证据图和渲染报告。

最终输出不是“论文真假判决”，而是一份能够回答以下问题的审计材料：

- 论文实际报告了什么？
- 哪些实验设置被披露，哪些仍缺失？
- 本地结果与论文数值相差多少？
- 差异是否可能来自设置或统计口径不一致？
- 哪些结论有来源，哪些只是推断，哪些证据不足？
- 下一步最值得补做什么实验？

## 3. 当前已经实现的核心功能

| 功能 | 当前状态 | 关键技术 | 输出 |
| --- | --- | --- | --- |
| MCP stdio Server | 已实现并验证 | FastMCP、MCP Python SDK | 5 个业务 Tool |
| 论文文本解析 | 已实现并验证 | pypdf、UTF-8 文本 Loader | 来源片段和定位符 |
| 实验结果读取 | 已实现并验证 | CSV/JSON/JSONL、statistics | 数值列统计摘要 |
| Claim 抽取 | 已实现并完成真实 E2E | Hy3、AsyncOpenAI、Pydantic | `extract_claims.json` |
| 指标对齐 | 已实现并完成真实 E2E | Hy3 语义映射、列名存在性校验 | MetricComparison |
| 确定性统计 | 已实现基础边界 | Python 标准库 | mean/stddev/count/delta |
| 可靠性评分 | 已实现并验证聚合逻辑 | 固定 Rubric、Python 聚合 | `reliability_score.json` |
| Artifact lineage | 已实现基础完整性链 | payload/file SHA-256、精确父 artifact 校验 | 篡改与混用拒绝 |
| Run lifecycle | 已实现并验证 | created/running/completed/failed 状态历史、错误脱敏 | `run_manifest.json` |
| Claim-Evidence-Result Graph | 已实现并验证 | Pydantic、确定性图校验 | `evidence_graph.json` |
| Markdown 报告 | 已实现并验证 | 确定性 Renderer | `reproscope_report.md` |
| 代码复现条件审计 | 不属于当前版本 | 尚无仓库级解析器 | 无 |
| 真实 Hy3 E2E | 0.5.0 已通过 | TokenHub、两次 JSON repair、五份 completed manifest | `docs/LIVE_VALIDATION_0_5_CN.md` |
| 双客户端验证 | 实际调用已完成 | CodeBuddy + Visual Studio Code 1.129.1 | VS Code 截图已归档；CodeBuddy 建议重新截图 |
| Demo GIF | 规划中 | 录屏工具 | 尚无文件 |

“确定性统计”已经支持非有限值过滤、零分母 unknown 语义、混合实验分组拒绝、显式单组筛选、metric alias registry
和基础尺度契约，但尚未支持自动逐组统计和复杂领域单位换算。

### 3.1 MCP stdio Server

- 使用 MCP Python SDK 和 FastMCP。
- `stdout` 保留给 MCP 协议消息。
- Hy3 Client 延迟初始化，因此缺少 API Key 时仍可完成 initialize 和 tools/list。
- 支持模块入口和 console script。

### 3.2 论文与实验材料读取

- PDF 文本层通过 pypdf 提取。
- Markdown、TXT、YAML 和日志按 UTF-8 文本读取。
- CSV、JSON 和 JSONL 进行结构化解析；表格型 JSON/JSONL 可进入确定性统计。
- 每个来源记录 SHA-256、路径、类型、长度、截断状态和局部 locator。

### 3.3 论文主张与实验设置抽取

Hy3 按严格 Pydantic Schema 返回：

- 核心 Claim 和 Claim 类型
- 报告数值和条件
- 实验设置及披露状态
- 缺失细节和复现影响
- 带 source ID 和 locator 的引用

Server 会删除不存在的 source ID 或 locator，并记录 warning。

### 3.4 论文指标与复现结果对齐

Hy3 提出论文指标到本地结果列的映射，并给出论文值、单位、方向、差异解释和证据。Python 只接受真实存在的 source ID
和数值列；找不到列时输出 `unmatched_reproduction_metric`，不会编造本地统计值。

当前已有本地 metric alias registry、混合实验分组约束和 percentage/fraction 换算；未知指标和复杂单位仍需要人工复核。

### 3.5 Python 确定性统计

对于成功映射的 CSV 或表格型 JSON/JSONL 数值列，Python 计算：

- 有效数值样本数
- 最小值和最大值
- 均值
- 样本标准差
- 绝对差
- 非零论文基准下的相对差

这些字段会覆盖 Hy3 返回的同名聚合值。非有限值会被过滤并记录数量；论文基准为零时不计算相对差，
严重度保持 `unknown`。当前已支持显式选择单一实验组，仍需补齐自动逐组统计和复杂领域单位边界。

### 3.6 可靠性评分

固定六维 Rubric：

| 维度 | 权重 |
| --- | ---: |
| 复现结果一致性 | 30% |
| 实验设置透明度 | 20% |
| 基线公平性 | 15% |
| 消融实验质量 | 15% |
| 统计报告质量 | 10% |
| 数据与实现可获得性 | 10% |

Hy3 给出维度级证据和初始判断，Python 重建维度、固定权重、总分和 band。证据不足维度使用
`insufficient_evidence` 和 `score=null`，不会按零分处理。总分是审计量表，不是论文整体质量或录用价值评分。

### 3.7 Artifact lineage

当前 lineage 覆盖：

- 原始来源 SHA-256
- paper/repro 来源角色匹配
- score 复用 claims/comparison 时的来源一致性
- report 组合三个分析 artifact 时的来源一致性
- graph 与三个上游 run ID 的一致性

当前已经形成来源级、直接父 artifact 级和报告级 lineage；统一 `run_manifest.json` 贯穿五个 Tool 的成功与失败
路径，并记录状态历史、来源、直接父工件和输出。

### 3.8 Markdown 审计报告

报告布局由 Python 固定生成，包含：

- Executive summary
- 核心 Claim 和证据
- 实验设置
- 指标比较、标准差、样本数和差异
- 设置差异和 unresolved questions
- 可选证据图摘要
- 六维 Rubric、风险和建议
- 缺失复现信息
- 来源清单、上游 artifact 路径、文件与 payload SHA-256、直接父级、run ID 和 warning

报告中的语义摘要、解释和建议来自 Hy3，统计字段和布局来自 Python，因此它是混合报告。报告运行还会输出
`report_manifest.json`，其中保存 Markdown 文件哈希和上游工件审计索引；manifest 不引用自身。

### 3.9 路径、密钥和 Prompt Injection 防护

- 输入必须位于 `REPROSCOPE_ALLOWED_ROOTS`。
- artifact 必须位于 `REPROSCOPE_WORKSPACE`。
- 单文件大小和 Prompt 字符总量受限。
- API Key 通过环境变量注入，仓库只包含占位符。
- 输入内容被标记为不可信数据，Hy3 输出必须通过严格 Schema 和引用校验。
- 确定性统计、评分聚合、lineage 和图验证不交给输入文档控制。

这些措施用于降低 Prompt Injection 风险，不构成“完全阻止所有 Prompt Injection”的保证。

### 3.10 Python 打包和客户端配置

- 使用 Hatchling 构建。
- 构建 wheel 和 sdist。
- 提供 `hy3-reproscope-mcp` console script。
- 提供 `.mcp.json` 项目级 stdio 配置示例。
- 本地 wheel 安装、依赖检查和 stdio Tool 发现已验证。

## 4. MCP Tools

| Tool | 功能 | 主要参数 | Hy3 调用 |
| --- | --- | --- | --- |
| `reproscope_extract_claims` | 抽取 Claim、设置和缺失项 | `paper_paths`、`focus` | 是 |
| `reproscope_compare_results` | 对齐论文指标和本地结果 | paper/repro paths、`metric_hints`、可选 claims artifact | 是 |
| `reproscope_score_paper` | 生成六维证据化评分 | paper/repro paths、prior artifacts | 是 |
| `reproscope_build_evidence_graph` | 构建并验证证据图 | claims/comparison/score paths | 否 |
| `reproscope_render_report` | 生成 Markdown 报告 | 三个分析 artifacts、可选 graph | 否 |

所有路径都受 workspace 或 allowed roots 策略约束。前三个 Tool 需要 `HY3_API_KEY`，但 Tool 发现阶段不需要。

## 5. 工作流程

```text
reproscope_extract_claims
    -> reproscope_compare_results
    -> reproscope_score_paper
    -> reproscope_build_evidence_graph
    -> reproscope_render_report
```

每一步都返回 `run_id`、来源、warning 和 artifact 路径。后续 Tool 使用前一步返回的相对 artifact 路径。

## 6. 技术架构

```mermaid
flowchart LR
    A[论文 PDF / Markdown / TXT] --> B[安全文件 Loader]
    R[CSV / JSON / JSONL / 文本日志] --> B
    B --> C[SHA-256 与证据定位]
    C --> D[Hy3 语义抽取与指标映射]
    D --> E[Pydantic 严格校验]
    E --> F[Python 确定性统计]
    F --> G[证据与 Artifact Lineage]
    G --> H[固定可靠性 Rubric]
    H --> I[Claim-Evidence-Result Graph]
    I --> J[确定性 Markdown Renderer]
    J --> K[MCP Client]
```

实际使用的关键技术：

- MCP Python SDK、FastMCP、stdio transport
- AsyncOpenAI、Hy3 OpenAI-compatible API
- Pydantic、pydantic-settings
- pypdf
- Python 标准库 `csv`、`json`、`statistics`、`hashlib`
- pytest、pytest-asyncio、Ruff
- Hatchling、wheel、sdist

当前没有使用 pandas、PyYAML、Jinja2、DuckDB、GROBID、Docling、OCR、数据库、外部搜索、多 Agent 或 Web UI。

## 7. Hy3 与 Python 的职责分工

| 阶段 | Hy3 | Python |
| --- | --- | --- |
| 文档理解 | Claim、设置、缺失项 | 文件读取、分段、哈希 |
| 指标对齐 | 指标语义和候选列 | 列存在性和本地统计 |
| 差异分析 | 原因和不确定性叙述 | delta 和阈值分级 |
| 评分 | 维度级证据判断 | 固定权重和总分 |
| 证据 | 支持/冲突语义 | locator、source hash、lineage |
| 报告 | 摘要、风险、建议 | 固定布局和 artifact |

## 8. 支持的输入格式

| 格式 | 支持方式 | 确定性统计 | 限制 |
| --- | --- | --- | --- |
| PDF | pypdf 文本层 | 否 | 不支持扫描 PDF OCR |
| Markdown | UTF-8 文本 | 否 | 不解析 Markdown AST |
| TXT | UTF-8 文本 | 否 | 非 UTF-8 失败 |
| CSV | `csv.DictReader` | 是 | 当前整列聚合 |
| JSON | JSON 解析和部分表格识别 | 是 | 只识别有限表格结构 |
| JSONL | 逐行 JSON | 是 | 字典记录进入统计 |
| YAML | 普通文本 | 否 | 不是结构化 YAML 解析 |
| LOG | 普通文本 | 否 | 没有专用日志 parser |

不支持 `.py`、`.toml`、lockfile 或代码仓库目录输入。纯扫描 PDF 会返回先执行 OCR 的提示，但 ReproScope 自身不执行
OCR。

## 9. 输出和 Artifact

默认 workspace 为 `.hy3-reproscope`：

```text
.hy3-reproscope/
  claims_<id>/extract_claims.json
  compare_<id>/compare_results.json
  score_<id>/reliability_score.json
  graph_<id>/evidence_graph.json
  report_<id>/reproscope_report.md
  report_<id>/report_manifest.json
  <run_id>/run_manifest.json
```

每个结构化结果包含 Schema 版本、run ID、source inventory、warning 和 artifact reference。来源记录 SHA-256；artifact
reference 记录输出文件哈希。每个运行目录的 `run_manifest.json` 不引用自身。

## 10. 安装

要求 Python 3.11 或更高版本。

从当前仓库安装：

```bash
cd mcp_servers/reproscope
python -m venv .venv
```

Windows：

```powershell
.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

Linux/macOS：

```bash
.venv/bin/python -m pip install -e ".[dev]"
```

仅在项目确实发布到 PyPI 后，才把下面命令改成正式安装方式：

```bash
python -m pip install hy3-reproscope-mcp
```

当前 README 不应声称已经发布 PyPI。

## 11. 环境变量

| 环境变量 | 默认值 | 用途 |
| --- | --- | --- |
| `HY3_API_PROVIDER` | `auto` | `auto`、`tokenhub`、`self_hosted` |
| `HY3_BASE_URL` | `http://127.0.0.1:8000/v1` | OpenAI-compatible API 地址 |
| `HY3_API_KEY` | 无 | 私有 API Key |
| `HY3_MODEL` | `hy3` | 模型名称 |
| `HY3_REASONING_EFFORT` | `high` | `no_think`、`low`、`high` |
| `HY3_MAX_TOKENS` | `16000` | 最大输出 Token |
| `HY3_TEMPERATURE` | `0.9` | sampling temperature |
| `HY3_TOP_P` | `1.0` | top-p |
| `HY3_TIMEOUT_SECONDS` | `120` | API 超时秒数 |
| `HY3_MAX_RETRIES` | `2` | SDK 重试次数 |
| `REPROSCOPE_ALLOWED_ROOTS` | 当前目录 | 允许读取的目录 |
| `REPROSCOPE_WORKSPACE` | `.hy3-reproscope` | artifact 目录 |
| `REPROSCOPE_MAX_FILE_MB` | `50` | 单文件大小限制 |
| `REPROSCOPE_MAX_SOURCE_CHARS` | `24000` | 单来源 Prompt 字符限制 |
| `REPROSCOPE_MAX_TOTAL_CHARS` | `120000` | 单次总 Prompt 字符限制 |
| `REPROSCOPE_LOG_LEVEL` | `INFO` | Server 日志级别 |

Server 不自动加载 `.env`。真实 Key 只能放在父进程或 MCP Client 私有环境中。

腾讯云 TokenHub 示例：

```dotenv
HY3_API_PROVIDER=tokenhub
HY3_BASE_URL=https://tokenhub.tencentmaas.com/v1
HY3_API_KEY=替换为本机私有密钥
HY3_MODEL=hy3-preview
HY3_REASONING_EFFORT=high
```

## 12. 启动 Server

```bash
hy3-reproscope-mcp
```

或：

```bash
python -m hy3_reproscope_mcp
```

stdio Server 会等待 MCP Client 连接。不要把它当成普通 CLI 运行后等待文本提示。

## 13. CodeBuddy / WorkBuddy 配置

项目中的 `.mcp.json` 提供标准 stdio 配置。Windows GUI Client 建议使用虚拟环境 Python 的绝对路径：

```json
{
  "mcpServers": {
    "hy3-reproscope": {
      "type": "stdio",
      "command": "C:/项目绝对路径/mcp_servers/reproscope/.venv/Scripts/python.exe",
      "args": ["-m", "hy3_reproscope_mcp"],
      "env": {
        "HY3_API_PROVIDER": "tokenhub",
        "HY3_BASE_URL": "https://tokenhub.tencentmaas.com/v1",
        "HY3_API_KEY": "YOUR_HY3_API_KEY",
        "HY3_MODEL": "hy3",
        "REPROSCOPE_ALLOWED_ROOTS": "C:/项目绝对路径/mcp_servers/reproscope",
        "REPROSCOPE_WORKSPACE": "C:/项目绝对路径/mcp_servers/reproscope/.hy3-reproscope"
      }
    }
  }
}
```

`YOUR_HY3_API_KEY` 只是占位符；运行真实 Hy3 Tool 前必须在客户端私有配置中替换，且不得提交替换后的文件。

验收时应确认 5 个 Tool 均可发现。用户声明已在 CodeBuddy 完成当前流程验证，但最终验收仍需补充
可独立复核的客户端版本、脱敏截图或录屏。

## 14. Cursor / Cline 配置

- Cursor：将同一 `mcpServers` 对象放入项目 `.cursor/mcp.json`。
- Cline：将同一对象粘贴到 MCP Servers 设置。
- 修改解释器、Key 或路径后重启 Server。
- 截图不得包含 API Key、私人论文路径或敏感响应。

Visual Studio Code 1.129.1 已发现全部五个 Tool，并完成真实比较调用。环境、结果、运行工件和截图见
`docs/CLIENT_VALIDATION_CN.md`。Cursor 和 Cline 现在属于可选的额外客户端。

## 15. 快速示例

仓库 `examples/` 只包含合成材料，不对应真实论文。

1. 提取 Claim：

```text
调用 reproscope_extract_claims：
paper_paths=["examples/sample_paper.md"]
focus="主要指标、基线、消融实验和阻碍复现的缺失信息"
```

2. 对比结果：

```text
调用 reproscope_compare_results：
paper_paths=["examples/sample_paper.md"]
reproduction_paths=["examples/sample_results.csv", "examples/sample_train.log"]
metric_hints=["accuracy", "latency_ms"]
```

3. 评分：使用相同材料，并传入前两步 artifact 路径。

4. 构图：传入 claims、comparison 和 score artifact 路径。

5. 报告：传入三个分析 artifact 和可选 graph artifact 路径。

示例 accuracy 的本地期望值：`n=5`、`mean=0.876`。该数值来自 Python 统计，不是 Hy3 自由生成。

## 16. 示例报告

生成后报告位于：

```text
.hy3-reproscope/report_<id>/reproscope_report.md
```

正式 README 可在完成 0.5.0 客户端 E2E 后补充一段脱敏报告摘录。不要提交真实论文、真实 API 响应或私人路径。

Demo GIF 占位：

```markdown
<!-- 完成录制后再启用，不得在文件不存在时声称已完成 -->
![Hy3 ReproScope Demo](docs/assets/reproscope-demo.gif)
```

## 17. 测试与构建

```bash
python -m ruff check .
python -m ruff format --check .
python -m pytest
python scripts/run_offline_eval.py
python -m build
```

2026-07-26 本地 Python 3.13.5 审计结果：

- Ruff lint 通过
- Ruff format check 通过
- 130 项测试通过
- 无 Key 五工具离线评测 2/2 案例、45/45 检查通过，Correct Abstention Rate 为 1.0
- wheel 和 sdist 构建成功
- 新虚拟环境安装 wheel 成功
- `pip check` 通过
- wheel 环境中 server/stdio 测试 3 项通过
- 安装后发现相同 5 个 Tool

`.github/workflows/reproscope-ci.yml` 配置 Python 3.11、3.12、3.13 矩阵。workflow 尚需推送后取得真实远端运行证据，
因此当前不能写“GitHub CI 已通过”。

## 18. 安全设计

- 路径 allowlist 和 artifact workspace 隔离
- 文件大小和 Prompt 字符上限
- SecretStr 和环境变量 Key 注入
- 无 Key 的延迟 Client 初始化
- 严格 Pydantic Schema，拒绝额外字段
- 无效 JSON 最多一次有限修复
- source ID、locator 和 SHA-256 校验
- 本地重算指标和评分聚合
- artifact/source lineage 校验
- 输入内容按不可信数据处理
- 不执行代码、不自动安装第三方依赖、不加载 pickle、不使用 `shell=True`

远程 Hy3 会接收来源片段和确定性摘要。发送前必须确认论文和实验数据不涉密，并符合所用云服务的数据策略。

## 19. 当前能力边界

当前版本支持：

- 论文和实验材料的证据化分析
- 已有本地实验结果的确定性整列统计
- 论文值和复现值的辅助对齐
- 来源、引用、评分和报告审计

当前版本不支持：

- 自动执行第三方代码
- 自动准备数据、训练、推理或评估
- 代码仓库级依赖和运行条件提取
- 扫描 PDF OCR
- 自动检测论文造假
- 自动判定论文“含金量”或录用价值
- 无实测数据的精确迁移性能预测

最准确的“代码复现”表述是：

> 当前版本主要支持论文实验复现分析，尚不执行或自动复现第三方代码。部分代码相关说明文件可以作为普通文本证据读取，
> 但尚未形成仓库级代码复现条件审计。

## 20. 已知限制

- NaN/Inf 和 paper value 为零的原 P0 已修复并增加回归测试。
- 混合 dataset/split/scenario/method 会阻止整列聚合；当前支持显式筛选单组，尚未自动逐组输出。
- 已支持基础 metric alias 与 percentage/fraction 安全换算；复杂领域单位和 linear/dB 自动换算仍不支持。
- `higher_is_better` 尚未进入本地结论规则。
- YAML 和日志仅作为文本，不是专用结构化 parser。
- PDF 只支持可提取文本层，不支持 OCR、公式或表格的可靠结构化恢复。
- evidence coverage 是维度级 citation 覆盖，不代表证据质量或独立性。
- artifact lineage 已覆盖来源、直接父 artifact、payload/file hash 和报告 manifest；跨系统签名与长期归档不在当前范围。
- Prompt Injection 只有缓解措施，没有绝对安全保证。
- 0.5.0 真实 Hy3 五工具流程和 Visual Studio Code 第二客户端已通过；CodeBuddy 持久化证据和 GIF 尚待补充。

## 21. 路线图

### P0：首次对外提交前（已完成）

- 已过滤 NaN/Inf 并记录忽略数量
- 已将零分母相对差和 severity 标为 unknown
- 已增加 CSV/JSON/JSONL 和零分母边界测试

### P1：当前 PR 后段

- dataset/split/scenario/method 自动逐组统计
- metric alias 和单位/尺度契约
- claim ID 跨 Tool 稳定关联
- 证据不足、设置不一致和 artifact 混用案例
- artifact 父 run 和内容哈希链

### P2：首次 PR 后

- 只读代码复现条件审计
- 更完整报告来源索引
- Development / Calibration / Held-out / Demo 案例集
- Unsupported Assertion Rate 和 Correct Abstention Rate

### P3：长期 Profile

- Research Reproduction Profile
- Technology Transfer Profile
- Wireless PHY Domain Profile
- Context-Aware Transfer Feasibility Analysis

长期路线遵循：

```text
Reproduce -> Audit -> Transfer
```

## 22. 项目目录

```text
mcp_servers/reproscope/
  .env.example
  .gitignore
  .mcp.json
  CHANGELOG.md
  LICENSE
  README.md
  README_CN.md
  pyproject.toml
  docs/
    ACCEPTANCE.md
    CURRENT_PROJECT_PLAN_CN.md
    DEMO_SCRIPT.md
    README_TEMPLATE_CN.md
  examples/
    sample_paper.md
    sample_results.csv
    sample_train.log
  src/hy3_reproscope_mcp/
    config.py
    errors.py
    evidence_graph.py
    hy3_client.py
    lineage.py
    loaders.py
    metrics.py
    models.py
    prompts.py
    renderer.py
    rubric.py
    server.py
    tools.py
    workspace.py
  tests/
```

## 23. 开源贡献说明

提交前请确认：

1. 修改基于 `feat/hy3-reproscope-mcp`，目标 base 是 `rhinobird2026`。
2. 不提交 `.env`、API Key、虚拟环境、cache、dist、临时 artifact、私人论文和私人日志。
3. 运行 Ruff、pytest 和 build。
4. 新增 Tool 或 Schema 时同步测试、README、CHANGELOG 和验收步骤。
5. 不把 Fake Client 测试写成真实 Hy3 E2E。
6. 不把 MCP 配置示例写成双客户端已验收。
7. 不把差异解释成论文造假。

当前已有本地实现提交，不建议重写历史。后续修复可使用类似提交信息：

```text
fix(reproscope): harden deterministic metric edge cases
```

文档准备可使用：

```text
docs(reproscope): add project plan and README draft
```

本模板本轮不执行 commit、push 或 PR。

## 24. License

Apache License 2.0，详见项目 `LICENSE`。

---

### 正式采用本模板前仍需补充

- 0.5.0 真实 Hy3 记录已写入 `docs/LIVE_VALIDATION_0_5_CN.md`
- 0.4.0 历史记录保留在 `docs/LIVE_VALIDATION_CN.md`
- CodeBuddy/WorkBuddy 当前版本的可独立复核截图或录屏
- Visual Studio Code 第二客户端证据已写入 `docs/CLIENT_VALIDATION_CN.md`
- GitHub Actions 真实运行链接
- Demo GIF/MP4 文件及尺寸
- 最终 PR 地址
- 若实际发布 PyPI，再补充发布版本和安装链接

### 当前不能使用的声明

- “自动检测论文造假”
- “自动判定论文含金量”
- “支持任意 PDF 或扫描 PDF OCR”
- “已完整支持代码自动复现”
- “双客户端证据已完整归档”（CodeBuddy 持久化截图仍待补充）
- “已发布 PyPI”
- “已完成 Demo GIF”
- “已在官方仓库合并”
- “Research/Transfer/Wireless PHY Profile 已实现”
