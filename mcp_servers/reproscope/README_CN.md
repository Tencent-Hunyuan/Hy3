# Hy3 ReproScope MCP Server

Hy3 ReproScope 是一个通过 MCP 使用的科研证据审查工具，提供论文复现审查、技术方案迁移评估和静态仓库复现条件审计。它使用 Hy3 理解论文、实验材料、专利说明、设计文档和开源方案，并由本地代码完成统计重算、固定量表聚合、来源校验、仓库静态解析和报告生成。

0.15.0 还提供实验性、建议性的 ISAC 物理层 Profile。通用审查仍是默认路径，ISAC 发现不会改变通用可靠性评分。

它以本地 stdio 模式运行，可接入 CodeBuddy、WorkBuddy、Cursor、Cline 等支持 MCP 的客户端。

本项目用于腾讯犀牛鸟 2026 腾讯混元大语言模型 【犀牛鸟实战issue】Build an MCP Server powered by Hy3 。

[English](README.md) | 简体中文

## 主要功能

- **提取实验主张**：识别论文中的指标、数据集、实验设置、基线、消融实验和缺失信息。
- **比较复现结果**：将论文指标映射到 CSV、JSON 或 JSONL 中的结果列，重新计算统计量，并在本地核对常见实验设置。
- **评估复现可靠性**：从结果一致性、实验设置、基线、消融、统计报告和实现可用性六个维度进行评价。
- **按需检查 ISAC 证据**：结合版本化本地注册表和经过引用校验的 Hy3 输出，整理通信感知假设、指标、证据等级和专项风险。
- **提取技术方案画像**：整理方案目标、组件、依赖、假设、资源要求以及实现、许可和来源信号。
- **评估迁移可行性**：结合目标项目背景，分析假设兼容性、组件复用方式、必要改造、风险和验证计划。
- **审计仓库复现条件**：静态提取 Python 版本、依赖、锁文件、入口、安装测试命令和环境变量名称。
- **组织审查证据**：保留文件来源、页码或行号、内容哈希和分析工件之间的关联。
- **生成结构化报告**：输出带证据引用和工件血缘的 JSON、证据图与 Markdown 报告。

## 工作方式

```mermaid
flowchart TB
    subgraph R["论文复现审查"]
        A["论文与补充材料"] --> B["提取实验主张"]
        C["复现结果与日志"] --> D["比较实验结果"]
        B --> D --> E["可靠性评分"] --> F["证据图与报告"]
    end
    subgraph T["技术方案迁移评估"]
        G["论文、专利或开源方案"] --> H["提取方案画像"]
        I["目标项目背景"] --> J["迁移可行性评估"]
        H --> J --> K["迁移证据图"] --> L["迁移决策报告"]
    end
    subgraph S["静态仓库复现条件审计"]
        M["Python 仓库"] --> N["元数据、依赖、入口与测试条件"] --> O["缺口和审计工件"]
    end
```

Hy3 负责语义提取、证据关联和差异解释；本地 Python 负责文件解析、统计计算、设置核对、引用校验、固定权重聚合、工件血缘和报告生成。模型输出不能覆盖本地确定性结果。

## MCP Tools

| Tool | 关键输入 | 输出 |
| --- | --- | --- |
| `reproscope_extract_claims` | 论文路径、分析重点和可选 `generic`/`isac_phy`/`auto` Profile | 实验主张、设置、缺失信息和可选 ISAC 建议性分析 |
| `reproscope_compare_results` | 论文路径、复现结果、指标提示、可选分组筛选/逐组维度和主张工件 | 指标映射、全局或逐组重算结果、差异和 Claim 关系 |
| `reproscope_score_paper` | 论文与复现材料、可选分组筛选、前序工件和仓库审计工件 | 六维评分和证据覆盖率 |
| `reproscope_build_evidence_graph` | 主张、比较和评分工件 | 经过校验的证据图 |
| `reproscope_render_report` | 前序工件、报告标题 | Markdown 审查报告与 JSON manifest |
| `reproscope_extract_solution_profile` | 方案材料、分析重点 | 目标、组件、依赖、假设、资源和证据缺口 |
| `reproscope_assess_transfer` | 原方案、目标背景、方案画像工件和可选仓库审计工件 | 六维迁移评分、复用方式、改造、风险和验证计划 |
| `reproscope_build_transfer_graph` | 方案画像和迁移评估工件 | 经过校验的迁移证据图 |
| `reproscope_render_transfer_report` | 方案画像、迁移评估和可选迁移图工件 | Markdown 决策报告与 JSON manifest |
| `reproscope_audit_repository` | Python 仓库目录、可选扫描文件上限 | 复现条件、来源清单、准备度指标和缺口 |

论文复现工作流调用前五个 Tool，方案评估工作流调用其后四个 Tool，仓库审计使用第十个 Tool。论文工作流的前三个
Tool 和方案评估的前两个 Tool 使用 Hy3；两类报告、两类证据图和仓库审计由本地代码生成。

### 只读 MCP Resources

Server 还提供以下只读资源，供客户端检查运行和版本信息：

| Resource | 用途 |
| --- | --- |
| `reproscope://metadata` | 包版本、Artifact Schema 和执行安全策略 |
| `reproscope://isac/registry` | ISAC 注册表版本、哈希和集合计数 |
| `reproscope://run/{run_id}/summary` | 已持久化运行的校验后恢复建议 |
| `reproscope://run/{run_id}/manifest` | 单次运行的校验后生命周期 manifest |

读取资源不会调用 Hy3、自动恢复运行或执行仓库代码。恢复摘要会区分可复用的已完成工件，以及需要人工检查或由
调用方重新发起的失败/运行中记录。

## 快速开始

准备以下环境：

- Python 3.11 或更高版本
- 可用的 Hy3 API Key
- 支持 stdio MCP 的客户端

### 1. 安装

```bash
cd mcp_servers/reproscope
python -m venv .venv
```

Windows：

```powershell
.\.venv\Scripts\python.exe -m pip install -e .
```

Linux / macOS：

```bash
./.venv/bin/python -m pip install -e .
```

当前版本需要从源码安装。

要复现已验证的 0.15.0 开发/CI 环境，先安装仓库内的精确版本锁文件，再以不重新解析依赖的方式安装本地项目：

```bash
python -m pip install --require-hashes -r requirements.lock
python -m pip install -e . --no-deps
```

当前锁文件固定包版本，并包含通用、源码和平台专用分发文件的 SHA-256。安装时必须使用
`--require-hashes`；未列出的下载文件或哈希不匹配会 fail-closed。

### 2. 添加到 MCP 客户端

下面以[腾讯云 TokenHub](https://cloud.tencent.com/document/product/1823/132252) 为例。请将路径和 API Key 替换为本机配置：

```json
{
  "mcpServers": {
    "hy3-reproscope": {
      "type": "stdio",
      "command": "C:/path/to/Hy3/mcp_servers/reproscope/.venv/Scripts/python.exe",
      "args": ["-m", "hy3_reproscope_mcp"],
      "env": {
        "HY3_API_PROVIDER": "tokenhub",
        "HY3_BASE_URL": "https://tokenhub.tencentmaas.com/v1",
        "HY3_API_KEY": "YOUR_HY3_API_KEY",
        "HY3_MODEL": "hy3",
        "HY3_REASONING_EFFORT": "high",
        "HY3_MAX_TOKENS": "16000",
        "HY3_TIMEOUT_SECONDS": "300",
        "REPROSCOPE_ALLOWED_ROOTS": "C:/path/to/Hy3/mcp_servers/reproscope",
        "REPROSCOPE_WORKSPACE": "C:/path/to/Hy3/mcp_servers/reproscope/.hy3-reproscope"
      }
    }
  }
}
```

### 3. 运行示例

`examples/` 提供论文、迁移、仓库和 ISAC 路径使用的公开合成材料，不对应真实论文或项目。

论文复现审查：

- `sample_paper.md`：论文实验描述
- `sample_results.csv`：五次复现实验结果
- `sample_train.log`：训练配置和单次运行日志

在 MCP 客户端中输入：

```text
请使用 hy3-reproscope 分析 examples/sample_paper.md，
并与 examples/sample_results.csv 和 examples/sample_train.log 中的复现结果比较。
提取主要实验主张，计算结果差异，完成可靠性评分，最后生成 Markdown 报告。
```

示例论文报告的准确率为 `0.91`。本地五次运行的均值为 `0.876`，绝对差异为 `-0.034`，相对差异为 `-3.7363%`。这些统计量由本地 Python 代码计算，Hy3 负责解释结果差异和证据缺口。

实验性 ISAC Profile：

- `sample_isac_paper.md`：合成的通感一体化材料
- `sample_radar_note.md`：雷达单领域的负例/证据不足材料

```text
请使用 reproscope_extract_claims 分析 examples/sample_isac_paper.md，
domain_profile 设置为 "auto"。列出 Profile 激活原因、证据等级、规范指标、
假设、建议性发现、注册表版本和 warning。
```

`domain_profile="generic"` 保持默认通用审查，`"isac_phy"` 显式启用，`"auto"` 仅在本地保守检测通过后启用。
显式启用也不会补造证据；没有有效引用的字段会被删除或降为 `unknown`。

技术方案迁移评估：

- `sample_solution.md`：需要 CUDA GPU 的源方案
- `sample_target_context.md`：CPU-only 工业网关的目标约束

```text
请使用 hy3-reproscope 分析 examples/sample_solution.md 的方案结构，
并结合 examples/sample_target_context.md 评估迁移可行性。
输出可直接复用和需要改造的组件、关键风险、验证计划，并生成迁移评估报告。
```

静态仓库复现条件审计：

```text
请使用 reproscope_audit_repository 审计 mcp_servers/reproscope，
列出 Python 版本约束、依赖和锁文件、启动入口、安装与测试命令、环境变量名称以及尚缺少的复现条件。
不要执行仓库中的任何代码或命令。
```

生成的 `repository_audit.json` 可通过 `repository_audit_artifact_path` 传给 `reproscope_score_paper` 或
`reproscope_assess_transfer`。Server 会校验工件完整性和精确父级关系，并将静态缺口并入实现可用性、证据可靠性、
依赖可行性或验证准备度；这些缺口不会自动改写分数。仓库与论文或原方案的对应关系由调用方提供，静态审计也不代表
依赖、入口或测试命令已经成功运行。

## 输入与输出

### 支持的文件

| 文件类型 | 用途 |
| --- | --- |
| PDF、Markdown、TXT | 论文、附录和实验说明 |
| CSV、JSON、JSONL | 结构化实验结果 |
| YAML、YML、LOG | 配置和训练日志；有界嵌套 YAML 与 key/value 日志摘要 |

`reproscope_audit_repository` 使用独立的受限扫描器，额外支持仓库根目录的 `pyproject.toml`、`setup.cfg`、
requirements 文件、Conda 环境文件、常见锁文件、README shell 代码块和有限数量的 `.py` 文件。它使用
`tomllib`、`configparser` 和 `ast` 静态解析，不会把发现的命令、入口或 Python 文件作为代码执行。

审计结果会记录 `execution_policy=static_read_only`，并提供默认拒绝的第三方执行预检。传入
`execution_command` 只会记录命令 SHA-256 并返回 `status=denied`、`executed=false`；服务不会启动命令、联网或安装依赖。
依赖下载哈希覆盖率通过 `download_hash_count`、`download_hash_coverage` 和 `download_hashes_complete` 暴露；当前
lockfile 已为通用、源码和平台专用分发文件提供 SHA-256 哈希。安装时使用 `--require-hashes`，哈希缺失或下载
文件被替换都会 fail-closed；审计仍会报告覆盖率和 `DOWNLOAD_HASHES_NOT_LOCKED`（仅在其他项目锁文件不完整时）。

YAML 使用安全、拒绝 alias 和自定义 Python tag 的解析器，并限制嵌套深度和节点数；LOG 保留原文行定位，同时只生成
有界的 key/value 结构摘要。输入文本始终是不可信证据；可通过 `REPROSCOPE_PROMPT_INJECTION_POLICY=reject`
在疑似指令内容处 fail-closed，但检测器是 best-effort，空信号不代表绝对安全。

### 实验分组

当 CSV、JSON 或 JSONL 同时包含多个实验组时，`group_filters` 用于在比较和评分 Tool 中选定同一个组：

```json
{
  "dataset": "Dataset-A",
  "split": "test",
  "method": "ours"
}
```

需要在一次比较中查看多个组时，可仅在 `reproscope_compare_results` 中使用：

```json
{
  "group_by": ["dataset", "method"]
}
```

Server 会在 Hy3 完成指标与列映射后，由 Python 为每个真实联合分组重算样本数、均值、样本标准差和相对论文值的差异，
并写入 `group_metric_comparisons`、Markdown 报告和证据图。全局混合聚合仍会被阻止。分组值比较忽略大小写，并支持
`dataset_name`、`data_split`、`model_name` 等常见别名；一次请求最多检查 100 个候选组合，超出时应先使用
`group_filters` 缩小范围。

当同一指标、来源和结果列至少得到两个分组结果时，Server 还会生成 `group_stability_summaries`，确定性计算组均值的
均值与样本标准差、观测范围、范围端点所在分组，以及相对论文值的最大绝对差异。该摘要用于揭示跨数据集、场景或方法的
波动，不把最小值和最大值称为“最差”或“最好”，也不会自动改变可靠性评分；dB 指标不计算“范围/论文值”百分比。

每个实际参与统计的全局或逐组指标还包含 `data_quality`：筛选后的总行数、有效数值、缺失值、非数值、非有限值和
有效比例。计数必须完整划分总行数，存在被排除值时会产生 warning，并在报告和证据图中保留。该诊断只披露输入数据的
完整性，不根据缺失比例自动降低可靠性评分。

### 输出工件

结果默认保存在 `.hy3-reproscope/`：

| 工件 | 内容 |
| --- | --- |
| `extract_claims.json` | 实验主张、设置、缺失信息、Profile 激活和可选 ISAC 分析 |
| `compare_results.json` | 指标映射、数据质量、全局/逐组重算结果、跨组稳定性、三态 Claim 关系与判定覆盖诊断 |
| `reliability_score.json` | 六维评分与证据覆盖率 |
| `evidence_graph.json` | 主张、来源、复现结果、评价关系和分层覆盖指标 |
| `reproscope_report.md` | 最终审查报告 |
| `report_manifest.json` | 报告输入工件、直接父级与 Markdown 文件哈希 |
| `solution_profile.json` | 技术方案的目标、组件、依赖、假设、资源和证据信号 |
| `transfer_assessment.json` | 条件化迁移评分、复用判断、改造、风险和验证计划 |
| `transfer_graph.json` | 源条件、目标背景、失效假设、组件迁移、风险和验证关系 |
| `transfer_report.md` | 技术方案迁移决策报告 |
| `transfer_report_manifest.json` | 迁移报告输入工件、直接父级与 Markdown 文件哈希 |
| `repository_audit.json` | 仓库元数据、依赖、入口、环境变量名称、准备度指标和复现缺口 |
| `run_manifest.json` | 每次 Tool 调用的状态历史、来源、父工件、输出和脱敏错误 |

每个 Tool 调用会创建独立的运行目录。成功运行返回主工件和 `run_manifest.json`；失败运行也会尽可能保留
状态为 `failed` 的 manifest，未知内部异常不会写入原始诊断文本。

当前 Schema 1.21 的 JSON 工件包含规范化 payload 哈希。比较、评分、两类证据图和迁移评估还会记录直接父工件的角色、run ID、路径和文件哈希；后续 Tool 会在组合工件前验证这些信息。最终报告列出实际读取的上游工件及其哈希，报告 manifest 另行记录审计信息和 Markdown 文件哈希。启用 Profile 的工件和运行 manifest 还会记录 Profile 版本与包内注册表哈希。报告 manifest 和运行 manifest 均不引用自身，以避免循环哈希。该机制可以检测意外修改和同源不同 run 的错误混用，但不属于数字签名或身份认证。

### Claim 判定覆盖诊断

`compare_results.json` 中的 `claim_relation_diagnostics` 由本地代码在清除未知 ID 和跨类别冲突后计算，记录
Claim 总数、完全支持、部分支持、冲突、未判定数量、未判定 ID 和判定覆盖率。存在 Claim 但没有任何有效关系时
覆盖率为 `0`；未提供 claims 工件或其中没有 Claim 时覆盖率为 `null`，表示不存在可计算的分母。

该诊断用于暴露 Hy3 尚未判断的 Claim，不衡量三态关系是否正确，也不会自动改变可靠性评分。

### 证据图覆盖语义

- `claim_evidence_coverage`：Claim 有直接来源或三态关系的综合覆盖率。
- `claim_source_coverage`：Claim 自身带有经过校验来源引用的比例。
- `reproduction_assessment_coverage`：Claim 关系来自直接依赖本地重算复现结果的评价节点的比例。
- `reproduction_support_ratio`：已经进入三态判断的 Claim 中，被标为完全支持的比例。
- `reproduction_partial_support_ratio`：已经进入三态判断的 Claim 中，被标为部分支持的比例。

复现评估覆盖率只说明给定结果材料进入了 Claim 比较链，不证明这些材料由独立团队产生，也不表示支持结论一定正确。
`partially_supports` 用于方向、适用条件或数值幅度只复现一部分的情况。同一 Claim 不能同时属于支持、部分支持和冲突；
Hy3 返回跨类别重复 ID 时，本地代码会删除该 Claim 的全部冲突关系并记录 warning。

### 实验性 ISAC Profile

ISAC Profile 是 `reproscope_extract_claims` 的可选层，不是独立 Server，也不提供额外评分。它包含版本化术语分类、
24 个规范指标、28 个假设和 12 条风险规则。Server 会记录注册表哈希，删除模型返回的注册表外 ID，并要求分类和
观测具有当前论文中经过校验的引用。缺少有效引用的 `pass` 或 `risk` 发现会降为 `unknown`。

Profile 区分纯理论、仿真、硬件在环、SDR、空口和真实数据集证据，但分类仍由模型辅助并需要人工复核。所有领域发现
均设置 `affects_score=false`；它不会预测目标性能、证明部署就绪，也不声称已经完成 held-out 领域校准。

仓库还提供基于显式 Evidence Card 标注的离线校准脚本 `scripts/run_isac_calibration.py`，输出激活与逐风险规则指标、
引用 exact-set accuracy、UAR/CAR、阈值选择和多次运行稳定性。阈值只从 calibration split 选择，再冻结应用到 held-out；
分组键和内容哈希用于阻止 split 泄漏。当前 fixture 完全由合成材料组成，不宣称专家标注或 held-out ISAC benchmark。
真实标签必须通过 `load_expert_calibration_cases` 导入；严格 CLI 门禁要求至少两名独立标注者、仲裁完成、split 冻结、
脱敏材料策略和每个案例的内容哈希。`evals/isac_expert_annotation_template.json` 是空模板，不是真实数据集。
严格导入还会校验去标识标注者/仲裁者 ID、协议版本、仲裁记录、观测到的一致性指标，以及逐案例源材料 SHA-256 清单；清单与 `content_hash` 不一致时拒绝评测。报告会输出标签与预测指纹，便于复核 held-out 结果而不公开脱敏全文。仓库仍不伪造专家标签，当前没有真实 UAR/CAR 或阈值 benchmark 结论。

## 可靠性量表

| 维度 | 权重 |
| --- | ---: |
| 复现结果一致性 | 30% |
| 实验设置透明度 | 20% |
| 基线公平性 | 15% |
| 消融实验质量 | 15% |
| 统计报告质量 | 10% |
| 数据与实现可用性 | 10% |

证据不足的维度不会被直接记为零分。实际完成评分的量表权重低于 50% 时，ReproScope 不生成总分，而是将结果标记为证据不足。

## 迁移可行性量表

| 维度 | 权重 |
| --- | ---: |
| 源方案证据可靠性 | 20% |
| 假设兼容性 | 20% |
| 依赖可满足性 | 15% |
| 资源可满足性 | 15% |
| 改造可控性 | 15% |
| 验证准备度 | 15% |

迁移量表同样要求至少 50% 的权重具备可评分证据。即使总分较高，只要存在高风险项或量表覆盖率低于 80%，结果也不会标记为 `promising`。

## 使用边界

- ReproScope 分析已有材料，不会自动执行论文代码或完成复现实验。
- 同一结果文件包含多个 dataset、split、scenario 或 method 时，ReproScope 会拒绝全表聚合；可通过 `group_filters` 选择单组，或用最多 100 个候选组合的 `group_by` 生成逐组结果。
- 跨组稳定性摘要只描述已提供分组的观测波动，不控制分组构成、样本量可比性或实验条件，因此不能单独证明稳健性或泛化能力。
- 数据质量诊断只统计结构化结果列中的值类型和有效比例；缺失机制、异常值成因及排除是否合理仍需结合实验设计人工判断。
- 证据图的复现评估覆盖率不验证复现者身份、实验独立性或数据来源真实性，不能等同于独立复现率。
- 已知比例指标可以在 percentage 与 fraction 之间确定性换算；常见线性指标只有在两侧都明确给出兼容单位时才会换算（例如 latency 的 s/ms、throughput 的 bps/kbps/mbps/gbps）。任一侧缺少单位或单位不在注册表时会返回 `unresolved_metric_unit` 并要求人工复核；dB 不会自动互转。
- 本地代码可以核对 epochs、optimizer、learning rate、batch size、weight decay、scheduler 和显式 seed。多值冲突时会保留 unknown/ambiguous，而不是选择其中一个值。
- 设置提取采用受限注册表和确定性规则，不是通用配置解析器；复杂嵌套配置、自定义字段和含糊自然语言仍需人工复核。
- 指标匹配涉及语义判断，未知或专业单位、分组统计和自定义指标仍需人工复核。
- 实验性 ISAC Profile 使用有界注册表和合成回归 fixture；其分类与风险发现仅供审查，不替代领域专家或真实系统验证。
- 评分反映当前材料对复现可靠性的支持程度，不用于判断学术不端、论文创新性或录用价值。
- 迁移评估只对给定目标背景成立；没有目标环境实测数据时，不提供性能点预测。
- 许可、专利和来源信息仅作为风险筛查信号，不构成专利有效性、侵权或其他法律结论。
- 调用远程 Hy3 API 时，论文和实验材料的文本片段会发送给相应服务，请勿上传不符合数据合规要求的内容。
- Server 只读取 `REPROSCOPE_ALLOWED_ROOTS` 内的文件，也不会执行输入文件中的命令或代码。
- 仓库审计忽略 `.env` 内容，只提取 `.env.example` 和 Python 静态语法中出现的环境变量名称；它不会验证依赖能否实际安装。
- 仓库审计受 Python 文件数、单文件大小和总扫描字节限制；出现截断时会返回 warning 和不完整扫描缺口。
- Schema 1.6 及以上 JSON 工件被修改后会校验失败；需要调整分析输入时应重新运行上游 Tool，而不是手动编辑工件。

## 开发

安装精确版本的开发/CI 依赖并运行检查：

```bash
python -m pip install --require-hashes -r requirements.lock
python -m pip install -e . --no-deps
ruff check .
ruff format --check .
pytest
python scripts/run_offline_eval.py
python scripts/run_transfer_offline_eval.py
python -m build --no-isolation
```

仓库根目录 `.github/workflows/reproscope-ci.yml` 会在 Linux、Windows、macOS 执行哈希锁定依赖安装、lint、
测试、离线评测、构建、发行包内容检查和 `pip check`，并在 Linux 补充 Python 3.12/3.13 任务；
`mcp_servers/reproscope/.github/workflows/ci.yml` 保留为抽取本项目后的可移植门禁模板。push/PR CI 不会调用真实
Hy3；在线验证只能通过手动 `workflow_dispatch`，并使用受保护的
`live-validation` 环境密钥。三条在线脚本强制使用 `REPROSCOPE_PROMPT_INJECTION_POLICY=reject`，打印前校验脱敏
JSON 摘要；若出现凭据字段、无效哈希、未完成 manifest 或任何非 `false` 的执行标记，门禁会失败。

`scripts/run_live_wheel_validation.py` 是独立的 wheel 冒烟工具。其 `--execute` 路径默认拒绝，必须同时设置
`REPROSCOPE_RUN_LIVE=1` 和显式的 `REPROSCOPE_ALLOW_CONTROLLED_EXECUTION=1`；它不是沙箱，不能指向未经审查的
第三方仓库。不带 `--execute` 时只检查 wheel 元数据和 SHA-256 摘要。

论文复现离线评测套件会用仓库内置的 Hy3 响应依次运行五个 Tool。两个案例分别核验正常评分和证据不足时的正确拒答，
共包含 49 项检查，不需要 API Key。可使用 `--output evaluation-result.json` 保存符合
[`evals/offline_evaluation_suite.schema.json`](evals/offline_evaluation_suite.schema.json) 的机器可读结果；
重复传入 `--fixture` 可运行自定义案例集。

迁移评测套件通过四个 Tool 回放正常迁移和目标背景不足两个案例，共包含 67 项检查，并单独测量正确拒答率。它使用
相同的机器可读结果 Schema，也支持 `--fixture`、`--workspace` 和 `--output`。

更多资料：

- [验收与客户端验证](docs/ACCEPTANCE.md)
- [双客户端验证记录](docs/CLIENT_VALIDATION_CN.md)
- [演示流程](docs/DEMO_SCRIPT.md)
- [0.15.0 实时验证记录](docs/LIVE_VALIDATION_0_15_CN.md)
- [0.15.0 脱敏实时验证索引](docs/LIVE_VALIDATION_0_15_INDEX.json)
- [接管与完善计划](docs/TAKEOVER_AND_COMPLETION_PLAN_CN.md)
- [0.5.0 真实 API 验证记录](docs/LIVE_VALIDATION_0_5_CN.md)
- [0.4.0 历史在线验证记录](docs/LIVE_VALIDATION_CN.md)

## License

[Apache License 2.0](LICENSE)
