# Hy3 ReproScope 当前方案完整备份

> 备份日期：2026-07-22
> 审计版本：`hy3-reproscope-mcp 0.4.0`
> 本地分支：`feat/hy3-reproscope-mcp`
> 目标分支：`Tencent-Hunyuan/Hy3:rhinobird2026`
> 文档性质：当前实现、验证证据、能力边界和长期决策的恢复基线，不代表最终 PR 已完成。

## 1. 项目背景

Hy3 ReproScope 是腾讯犀牛鸟 2026 实战 Issue “Build an MCP Server powered by Hy3”的参赛实现。项目以本地
stdio MCP Server 的形式向 CodeBuddy、WorkBuddy、Cursor、Cline 等 MCP Client 暴露科研复现审计工具，内部通过
OpenAI-compatible API 调用 Hy3。

项目试图解决的问题不是自动判断论文真假，而是把论文或技术文档、复现实验结果、配置和日志组织成可追溯的分析链：

```text
论文材料 -> 主张与实验设置 -> 本地结果 -> 指标对齐 -> 确定性统计
        -> 差异与证据分析 -> 可靠性量表 -> 证据图 -> 审计报告
```

当前参赛版本首先完成“实验复现证据分析”的基础闭环。代码仓库静态审计、受控执行、领域 Profile 和迁移可行性分析属于
后续阶段，不能包装成当前已有能力。

## 2. Git 与开源提交目标

### 2.1 仓库关系

| 角色 | 地址或分支 |
| --- | --- |
| 用户 Fork | `https://github.com/Cetaceos/Hy3.git` |
| 官方仓库 | `https://github.com/Tencent-Hunyuan/Hy3.git` |
| 本地功能分支 | `feat/hy3-reproscope-mcp` |
| 官方目标分支 | `rhinobird2026` |
| 最终 PR | `Cetaceos/Hy3:feat/hy3-reproscope-mcp` -> `Tencent-Hunyuan/Hy3:rhinobird2026` |

### 2.2 2026-07-22 本地状态

- `git rev-parse --show-toplevel` 已确认当前操作位于预期克隆仓库根目录；可提交文档不固化本机盘符路径。
- `origin` 指向 `Cetaceos/Hy3`，`upstream` 指向 `Tencent-Hunyuan/Hy3`。
- 当前分支为 `feat/hy3-reproscope-mcp`。
- 相对本地 `upstream/rhinobird2026` 为 `ahead 4, behind 0`，且 merge-base 祖先检查通过。
- 当前已有 4 个本地提交，不应把本项目再描述为“尚未形成第一次本地 commit”。
- 审计开始时工作树干净，项目文件均已被 Git 跟踪。
- 本地不存在 `origin/feat/hy3-reproscope-mcp` 远端跟踪引用；本轮远端只读查询超时，因此不能仅凭本地状态断言
  功能分支是否已经推送。
- 当前 4 个实现提交如下：

```text
519e73f feat(reproscope): add Hy3 paper reproduction audit MCP server
bd28a2d feat(reproscope): add artifact lineage and evidence-aware scoring
ade75bd ci(reproscope): add package quality workflow
2ad09d8 feat(reproscope): add deterministic evidence graph
```

### 2.3 提交原则

- 不改写这 4 个已有提交，除非后续明确决定进行历史整理。
- 当前新增文档应作为独立文档提交处理，但本轮不执行 commit、push 或 PR。
- 最终 PR 的 base 必须是 `Tencent-Hunyuan/Hy3:rhinobird2026`，不能误选 `main`。
- `.env`、密钥、虚拟环境、缓存、构建目录、私有论文、私有日志、临时 artifact、客户端私人配置和 IDE 私有配置
  不得进入提交。

## 3. 当前项目定位

当前最准确的一句话定位是：

> Hy3 ReproScope 是一个基于 MCP 和 Hy3 的论文复现实验证据审计 Server。Hy3 负责语义理解，Python 负责确定性
> 文件校验、统计计算、证据血缘、评分聚合和报告生成。

当前版本主要支持论文实验复现分析，尚不执行或自动复现第三方代码。它评估的是“当前材料对复现可靠性和实验严谨度
结论的支持程度”，不是论文真伪、创新性、录用价值或学术不端判定。

## 4. 当前核心方法论

长期方法论是：

```text
Reproduce -> Audit -> Transfer
```

三个阶段的含义如下：

1. `Reproduce`：读取论文与本地结果，重算可确定计算的指标，并确认实验设置和证据是否足够。
2. `Audit`：把主张、结果、来源、缺失信息和推断关系组织成可追溯的审计链。
3. `Transfer`：在目标背景明确、证据充足时，分析方法迁移条件和风险；当前尚未实现。

核心工程原则：

- Hy3 可以理解语义，但不能替代本地数值计算和来源校验。
- Python 可以证明“计算过程确定”，不能证明“模型语义判断必然正确”。
- 未知不是零分，缺失证据不能被模型自行补齐。
- 差异不等于错误，更不等于造假。
- 每个高影响结论都应能回到来源、定位符、内容哈希或本地计算。

## 5. 当前总体架构

```mermaid
flowchart LR
    A[论文 PDF / Markdown / TXT] --> B[安全文件加载]
    R[CSV / JSON / JSONL / 文本日志] --> B
    B --> C[SHA-256 与证据分段]
    C --> D[Hy3 结构化语义分析]
    D --> E[Pydantic 严格校验]
    E --> F[Python 指标重算]
    F --> G[来源与 Artifact Lineage]
    G --> H[固定六维 Rubric 聚合]
    H --> I[Claim-Evidence-Result Graph]
    I --> J[确定性 Markdown Renderer]
    J --> K[MCP Client]
```

### 5.1 模块清单

| 文件 | 主要职责 | 主要公开接口 | 关键依赖 | 成熟度 | 测试 | 首次提交影响 |
| --- | --- | --- | --- | --- | --- | --- |
| `__main__.py` | `python -m` 入口 | `main()` | `server` | 已验证 | stdio 测试 | 必需 |
| `server.py` | FastMCP、lifespan、stdio | `create_server`、`main`、`mcp` | MCP、config、tools | 已验证 | server/stdio | 必需 |
| `config.py` | 环境变量和 provider 配置 | `Settings` | pydantic-settings | 已验证 | config | 必需 |
| `hy3_client.py` | AsyncOpenAI 调用、JSON 修复 | `Hy3Client` | openai、Pydantic | Mock 合约和真实 TokenHub 0.4 E2E 已验证 | hy3_client、在线记录 | 必需 |
| `loaders.py` | 文件解析、分段、统计摘要 | `load_sources`、Loaded 类型 | pypdf、标准库 | 核心可用，已过滤非有限数值 | loaders | 必需 |
| `metrics.py` | 均值/标准差映射结果后的差异计算 | `compute_metric_differences` | loaders、models | 零分母和未匹配 severity 已归 unknown | metrics/tools | 必需 |
| `models.py` | 严格 Pydantic Schema | Source、Tool Result、Graph 模型 | Pydantic | 已验证，部分未来类型未落地 | models | 必需 |
| `prompts.py` | 结构化 Prompt 和注入缓解指令 | `build_structured_messages` | JSON、Pydantic | 已实现，不能视为绝对防护 | 间接覆盖 | 必需 |
| `rubric.py` | 固定权重、unknown-aware 聚合 | `normalize_score`、`rubric_payload` | models | 可用，仍有语义边界 | rubric/tools | 必需 |
| `lineage.py` | 来源哈希和角色匹配 | score/report/graph lineage validators | models | 来源级可用，artifact 级不完整 | report/tools/graph | 必需 |
| `evidence_graph.py` | 确定性证据图构建和图校验 | `build_graph`、`validate_evidence_graph` | models、errors | 已验证但仍属早期版本 | evidence_graph | 可选增强 |
| `renderer.py` | 确定性 Markdown 布局 | `render_markdown_report` | models | 已验证，语义内容仍来自 Hy3 | report | 必需 |
| `workspace.py` | 允许目录、大小限制、artifact I/O | `Workspace`、SHA-256 helpers | pathlib、hashlib | 已验证 | loaders/report/tools | 必需 |
| `tools.py` | 5 个 MCP Tool 和业务编排 | `register_tools` 及业务函数 | 全部核心模块 | 基础闭环已实现 | tools/server/stdio | 必需 |
| `errors.py` | 安全领域错误类型 | `ReproScopeError` 子类 | 标准库 | 类型齐全，部分未使用 | 间接覆盖 | 非阻塞 |
| `tests/` | 单元、服务、stdio 和打包前回归 | pytest cases | pytest、MCP ClientSession | 52 项通过 | 自身 | 必需 |

## 6. 当前 MCP Tools

| Tool | 输入 | 核心输出 | Hy3 调用 | 当前状态 |
| --- | --- | --- | --- | --- |
| `reproscope_extract_claims` | 论文/说明文件、focus | Claim、设置、缺失项、引用 | 是 | 真实 TokenHub 0.4 E2E 已通过 |
| `reproscope_compare_results` | 论文、复现结果、metric hints | 指标映射、差异、设置差异 | 是 | 真实 E2E 已通过；分组约束仍待加强 |
| `reproscope_score_paper` | 论文、可选复现材料和上游 artifact | 六维评分、风险、建议 | 是 | 真实 E2E 已通过；评分语义需谨慎 |
| `reproscope_build_evidence_graph` | claims/comparison/score artifacts | 图节点、边和覆盖指标 | 否 | 真实工作流和单元测试均通过 |
| `reproscope_render_report` | 三个分析 artifact、可选 graph | Markdown 报告 | 否 | 真实工作流和测试均通过 |

前三个 Tool 依赖 Hy3；后两个 Tool 使用已经存在的结构化 artifact，不再调用 Hy3。

## 7. 当前输入与输出

### 7.1 输入格式矩阵

| 格式 | 实际支持层级 | 确定性统计 | 定位 | 关键限制 |
| --- | --- | --- | --- | --- |
| PDF | 文本层解析 | 否 | 页码和页内行段 | 不支持 OCR；扫描 PDF 返回提示 |
| Markdown | UTF-8 文本 | 否 | 行号 | 不解析 Markdown AST |
| TXT | UTF-8 文本 | 否 | 行号 | 非 UTF-8 会失败 |
| CSV | 结构化解析 | 是，整列统计 | 渲染摘要行号 | 不分组；无单位换算；只保留前 30 行样例到摘要 |
| JSON | 语法解析；部分表格识别 | 是，特定表格形态 | 渲染摘要行号 | 只识别顶层列表或 records/results/runs/metrics 列表 |
| JSONL | 逐行 JSON 解析 | 是，字典记录 | 渲染摘要行号 | 非字典记录不进入统计 |
| YAML | 仅 UTF-8 文本 | 否 | 行号 | 未使用 PyYAML，不是结构化 YAML 解析 |
| LOG | 仅 UTF-8 文本 | 否 | 行号 | 没有专用日志 parser |
| Python/TOML/lockfile | 未支持 | 否 | 无 | 不能据此声称仓库级代码复现审计 |

### 7.2 大文件和截断

- 单文件先受 `REPROSCOPE_MAX_FILE_MB` 限制，默认 50 MB。
- 进入 Prompt 的单来源文本默认最多 24000 字符，总量默认最多 120000 字符。
- 截断会写入 `[TRUNCATED]` 并产生 `SOURCE_TRUNCATED` warning，不是静默截断。
- SHA-256 对完整原始字节计算；引用定位只覆盖送入 Prompt 的片段。
- CSV、JSON 等仍可能先完整读入内存再生成摘要，字符限制不是流式内存限制。

### 7.3 输出

- `extract_claims.json`
- `compare_results.json`
- `reliability_score.json`
- `evidence_graph.json`
- `reproscope_report.md`
- Tool 返回中的 `run_id`、`sources`、`warnings`、`artifacts` 和内容哈希

## 8. 已经实现并验证的功能

本节只列有代码和本地测试或运行证据的能力。

- FastMCP Server 可在无 API Key 时初始化并发现 5 个 Tool。
- `python -m hy3_reproscope_mcp` 可通过真实 stdio 子进程完成 initialize 和 tools/list。
- wheel 安装后仍能发现相同 5 个 Tool。
- 配置只从环境变量读取，SecretStr 不在普通模型输出中泄漏。
- 输入路径必须位于允许根目录，artifact 必须位于 workspace。
- 文件大小、总 Prompt 字符数和单来源字符数有限制。
- CSV、表格型 JSON/JSONL 可计算 count、min、max、mean 和 sample stddev。
- 复现均值、标准差、样本数、绝对差和非零基准的相对差由 Python 重算。
- Hy3 返回的未知 source ID 和 locator 会被删除并产生 warning。
- 六个固定 Rubric 维度和权重由 Python 重建，总分和 band 由 Python重算。
- 证据不足维度可使用 `insufficient_evidence` 和 `score=null`，不会按零分处理。
- 论文-only 模式会取消结果一致性评分，限制置信度，并阻止 strong band。
- 来源 SHA-256 可阻止明显的跨论文、跨复现文件混用。
- 确定性证据图校验重复 ID、悬空端点、非法端点、来源闭合和指标篡改。
- Markdown 报告由固定 Python renderer 组织，而不是让 Hy3自由生成整个文档。
- Python 3.13.5 本地环境中 52 项测试通过，Ruff、build、wheel 安装和 `pip check` 通过。

## 9. 已经实现但尚未充分验证的功能

- 0.4.0 已使用腾讯云 TokenHub `hy3` 跑通 5 Tool 完整工作流；脱敏记录见
  `docs/LIVE_VALIDATION_CN.md`。成功路径没有触发 JSON repair，因此 repair 的真实在线触发仍未验证。
- 用户声明已在 CodeBuddy 完成手动验证，结果与当前项目描述基本一致；本轮未独立控制客户端或复核截图。
- Cursor 或 Cline 第二客户端验收尚未完成。
- GitHub Actions workflow 已编写，但功能分支未确认推送，因此远端 CI 运行证据尚不可用。
- PDF 空文本/OCR 提示有测试；真实复杂论文 PDF、跨栏 PDF 和公式表格抽取质量缺少评测。
- console script 文件在 wheel 环境中存在；本轮 wheel stdio 验证使用了模块入口测试，未单独保留 console script 会话录像。

## 10. 已经实现但仍不成熟的功能

- 指标列由 Hy3语义映射，Python只验证 source ID 和列名确实存在，未验证数据集、split、scenario、方法和单位一致。
- 整列统计可能把多个 dataset/split/scenario 混合在一起。
- 空值和非数值会被跳过；非有限值会被过滤并记录 `ignored_non_finite`，普通缺失率仍未形成独立 warning。
- paper value 为零时相对差保持 `None`，severity 重置为 `unknown`，并产生
  `RELATIVE_DELTA_UNDEFINED` warning。
- `higher_is_better` 被保留但未参与结论或严重度的本地计算。
- 证据图中 assumption、project_context、transfer 和 partially_supports 等类型已定义，但构建器未实际生成完整链路。
- comparison Tool 不接收 claims artifact，`supported_claim_ids` 和 `contradicted_claim_ids` 可能与独立 claims run 的 ID 不一致。
- 图的 claim evidence coverage 表示“有来源或关系”，不等于“有独立复现实验证据”。
- Prompt 中有注入缓解指令，但这不是形式化隔离，README 不应承诺绝对阻止 Prompt Injection。
- Renderer 布局确定，但其中的摘要、解释和建议仍来自 Hy3，因此应称为混合报告。

## 11. 部分实现的功能

- EvidenceKind：图节点和边区分 observed、deterministically_derived、inferred、unknown；上游每个 Claim、设置、评分字段
  尚未形成完整 EvidenceKind 链。`computed` 和 `speculative` 目前几乎未进入实际构建流程。
- Artifact lineage：验证来源角色、source ID 和内容哈希；尚未验证 artifact 文件自身哈希或所有精确父 artifact ID。
- Run lineage：证据图记录三个上游 run ID；score/report 的上游 run 关系未形成统一 manifest。
- 代码材料读取：可把 `.md`、`.txt`、`.yaml`、`.log` 当文本，但不支持 `.py`、`.toml`、lockfile 和仓库扫描。
- 报告来源索引：包含 source ID、路径、类型、SHA-256 和 run ID；不包含所有上游 artifact 路径及其哈希。
- Prompt Injection 防护：有系统指令、结构化 JSON 包装、Pydantic 校验和本地重算，但没有可信内容隔离证明。

## 12. 首次提交前阻塞项完成情况

这里的“首次提交”指首次推送到 Fork 或形成对外 Draft PR；本地 commit 已经存在。

### P0-1 有限数值安全：已完成

- `_numeric_stats` 过滤 `NaN`、`+Inf`、`-Inf`，并记录忽略数量。
- CSV、JSON、JSONL 均增加非有限值回归测试。
- 严格 Pydantic 模型设置 `allow_inf_nan=False`。

### P0-2 零分母差异语义：已完成

- paper value 为零时不保留 Hy3 提供的 severity。
- `relative_delta_percent=null`、`severity=unknown`，并输出
  `RELATIVE_DELTA_UNDEFINED` warning。
- 未匹配或缺少映射的指标同样重置为 `unknown`。

这两个原 P0 已有定向回归测试，并在真实 E2E 的缺失 paper value 路径中保持 unknown 语义。

## 13. 首次提交后建议实现的功能

- P1：按 dataset/split/scenario/method/seed 分组统计，避免错误聚合。
- P1：metric alias registry 和单位/尺度契约，至少覆盖 percentage、fraction、linear、dB。
- P1：comparison 可选接收 claims artifact，稳定支持/冲突关系的 claim ID。
- P1：补充证据不足、设置不一致、artifact 混用拒绝和零分母案例。
- P1：artifact 自身哈希和精确父 artifact lineage。
- P1：修订正式 README 的 Prompt Injection 绝对化表述。
- P2：只读的代码复现条件审计，不执行代码。
- P2：更明确的 evidence coverage 定义和报告来源索引。

## 14. 长期可扩展功能

- Research Reproduction Profile
- Technology Transfer Profile
- Wireless PHY Domain Profile
- Context-Aware Transfer Feasibility Analysis
- 领域指标注册表和校准集
- Development / Calibration / Held-out / Demo Cases
- Unsupported Assertion Rate
- Correct Abstention Rate
- 可选的受控执行方案；只有建立独立安全模型后才考虑

这些方向不应进入当前首次 PR 的必需范围。

## 15. 实验复现能力边界

当前支持的是“结果和证据分析”，不是完整实验执行：

```text
论文或技术文档
  -> Hy3 抽取 Claim 和设置
  -> 本地结果文件读取
  -> Hy3 指标语义映射
  -> Python 整列统计和差异计算
  -> Hy3 差异解释
  -> Python 证据校验、评分聚合、图和报告
```

当前不会准备数据、训练模型、运行推理、执行评估脚本或自动复现实验。结果差异只能说明当前材料中的观测不一致，不能
直接推出论文错误、实验造假或学术不端。

## 16. 代码复现能力边界

### 16.1 等级结论

当前属于“Level 0 部分能力”，不达到完整 Level 0，也不达到 Level 1：

- 可读取 README/说明类 Markdown、requirements.txt、普通 YAML 和日志文本。
- 不支持 `.py`、`.toml` 和 lockfile 输入。
- 没有代码仓库目录输入接口。
- 不结构化解析 Python 版本、依赖、安装命令、运行命令、checkpoint、硬件和环境变量。
- 不执行任何第三方代码，不创建执行沙箱，也不记录第三方代码运行环境。

因此当前不能称为“自动代码复现”，也不宜声称已完成“代码复现条件审计”。准确表述是：

> 当前版本主要支持论文实验复现分析，尚不执行或自动复现第三方代码。部分代码相关说明文件可作为普通文本证据读取，
> 但尚未形成仓库级静态复现条件审计。

## 17. Hy3 与 Python 的职责分工

| Hy3 负责 | Python 负责 |
| --- | --- |
| 识别论文主张、设置和缺失项 | 文件路径、大小和 UTF-8 校验 |
| 理解指标语义并提出列映射 | 检查列是否真实存在 |
| 解释差异可能原因 | 计算 mean、sample stddev、count、delta |
| 给出 Rubric 维度的证据化初始评分 | 重建固定维度、权重、总分和 band |
| 生成风险、建议和不确定性叙述 | 校验 citation、source hash 和 lineage |
| 判断文本中的支持、冲突和缺失语义 | 构建和校验证据图、渲染 Markdown |

Python 的确定性只覆盖明确编码的操作，不能为 Hy3 的语义映射和解释背书。

## 18. EvidenceKind 与证据原则

当前枚举包括：

- `observed`：来源中有可定位内容，或输入 artifact 本身是直接材料。
- `deterministically_derived`：Python 从已记录来源执行确定性计算得到。
- `computed`：兼容保留类型，当前主图主要使用 `deterministically_derived`。
- `inferred`：依赖语义解释或聚合判断。
- `speculative`：假设性关系；当前构建器尚未系统使用。
- `unknown`：缺少足够来源或不能分类。

原则：

1. 引用存在不等于 Claim 为真，只能证明“来源报告了该内容”。
2. 确定性计算正确不等于输入数据或实验设计正确。
3. inferred/speculative 不能因为进入图就升级为 observed。
4. 缺少证据时应输出 unknown 或拒绝评分。
5. 高影响结论应同时保留来源和推理类型。

## 19. Artifact lineage

### 已实现

- 每个加载来源记录 source ID、路径、类型和完整字节 SHA-256。
- 上游 artifact 保存来源清单。
- score 复用 claims/comparison 时会将来源哈希与当前输入文件比较。
- report 会比较 claims、comparison 和 score 的 paper/repro 来源角色与哈希。
- graph 还会核对三个上游 run ID。

### 尚未实现

- 下游接收的是 artifact 路径，没有同时接收并验证调用方返回的 ArtifactReference hash。
- 用户修改 artifact JSON 后，只要保留符合 Schema 的来源哈希，当前可能仍被接受。
- 同一原始来源的不同 claims/comparison/score run 可以被报告组合；没有统一的父 artifact manifest。
- `RunManifest` 模型存在，但没有贯穿 Tool 生命周期。

因此当前是“来源级 lineage”，不是完整不可篡改的 artifact provenance 系统。

## 20. 当前评分体系

固定六维和权重：

| 维度 | 权重 |
| --- | ---: |
| 复现结果一致性 | 30% |
| 实验设置透明度 | 20% |
| 基线公平性 | 15% |
| 消融实验质量 | 15% |
| 统计报告质量 | 10% |
| 数据与实现可获得性 | 10% |

Python 会重建维度和权重，并按有分数维度的覆盖权重归一化。`rubric_coverage < 0.5` 时不生成总分。没有独立复现
材料时，结果一致性维度不评分，置信度不超过 0.5，strong band 被禁止。

局限：

- 维度分数本身来自 Hy3 的证据化判断，仍有主观性。
- 当前没有独立 `not_applicable` 状态，只有 assessed 和 insufficient_evidence。
- `evidence_coverage` 是“有至少一个 citation 的已评分维度权重”，不是证据质量、数量或独立性度量。
- 两位小数总分可能给人伪精确感，应在 README 和报告中强调量表用途。
- `insufficient` band 同时承担低总分区间和证据不足含义，语义仍需整理。
- 不使用期刊影响因子作为论文可靠性核心标签，不把论文整体标成“高质量/低质量”。

## 21. 当前案例与测试体系

### 21.1 合成案例

- `examples/sample_paper.md`：合成论文主张、设置、基线和消融描述。
- `examples/sample_results.csv`：5 个 seed 的 accuracy 和 latency。
- `examples/sample_train.log`：合成训练日志文本。

这些材料不对应真实论文，可以用于演示，不构成真实 Hy3 质量评测集。

### 21.2 自动测试

2026-07-22 在 Python 3.13.5 上：

| 验证 | 结果 | 性质 |
| --- | --- | --- |
| `pip install -e ".[dev]"` | 通过 | 本地开发安装 |
| `ruff check .` | 通过 | 静态检查 |
| `ruff format --check .` | 通过，26 files formatted | 格式检查 |
| `pytest -q` | 46 passed | 单元与 MCP 回归 |
| `python -m build` | wheel/sdist 构建成功 | 打包 |
| 干净 venv 安装 wheel | 通过 | 安装验证 |
| wheel 环境 `pip check` | 通过 | 依赖一致性 |
| wheel 环境 server/stdio 测试 | 3 passed | Tool Schema 和真实 stdio |
| wheel 环境 Tool 列表 | 5 个 Tool | 安装后发现 |

一个内联 stdio smoke 命令因 PowerShell 引号解析失败，属于审计命令编写问题；随后使用 wheel 环境运行现有
`test_server.py` 和 `test_stdio.py` 完成等价且更稳定的验证，不是代码失败。

### 21.3 当前缺少的案例

- dataset/split/scenario 混合拒绝或分组
- 单位和尺度不一致
- 证据严重不足时的正确 abstention
- 实验设置不一致导致不可比较
- 同源不同 run artifact 混用
- 第二 MCP Client 和 Demo GIF

## 22. 已知问题和技术债务

| ID | 问题 | 影响 | 优先级 |
| --- | --- | --- | --- |
| T-001 | NaN/Inf 未过滤 | 已修复：过滤并记录忽略数量 | Closed |
| T-002 | paper value 为零时 severity 可能保留 Hy3 值 | 已修复：相对差为空且 severity=unknown | Closed |
| T-003 | 无分组统计 | 可能混合不同实验 | P1 |
| T-004 | 无单位/尺度本地校验 | percentage/fraction/dB 可能错配 | P1 |
| T-005 | claim ID 未跨 extract/compare 稳定关联 | 图关系可能丢失 | P1 |
| T-006 | artifact 自身哈希和父 run lineage 不完整 | 同源 artifact 可被错误组合 | P1 |
| T-007 | EvidenceKind 未贯穿全部字段 | 证据语义不完整 | P2 |
| T-008 | YAML/日志仅按文本读取 | README 必须明确层级 | P1 文档 |
| T-009 | Prompt Injection 只有缓解措施 | 不应使用绝对安全表述 | P1 文档 |
| T-010 | 部分 error 和 RunManifest 未使用 | 增加认知负担 | P3 |
| T-011 | 报告不列全部 artifact 路径与哈希 | 审计索引不完整 | P2 |
| T-012 | CI workflow 尚无远端运行证据 | 不能声称 CI 已通过 | PR 前验证 |

## 23. P0-P3 路线图

| 优先级 | 工作 | 收益 | 主要文件 | 测试 | 风险 | 是否适合当前 PR |
| --- | --- | --- | --- | --- | --- | --- |
| P0 | 过滤非有限数值 | 防止崩溃和 NaN 污染 | loaders、tests | CSV/JSON/JSONL NaN/Inf | 低 | 已完成 |
| P0 | 零分母 severity 归 unknown | 消除伪确定结论 | metrics、models、tests | paper=0 边界 | 低 | 已完成 |
| P1 | 分组统计与实验键约束 | 防止跨实验聚合 | loaders、metrics、models | 多 dataset/split | 中 | 建议 |
| P1 | metric alias 和单位契约 | 降低错误映射 | metrics、prompts、models | percentage/fraction/dB | 中 | 建议 |
| P1 | 补齐四类 E2E 合成案例 | 证明拒答和 lineage | examples、tests、docs | 端到端测试 | 中 | 建议 |
| P1 | 稳定 claim ID 和父 artifact lineage | 提高图与报告一致性 | tools、models、lineage | 同源不同 run | 中 | 可在当前 PR 后段 |
| P2 | 静态代码复现条件审计 | 扩展到代码材料 | 新 loader/schema/tool | 仓库 fixture | 中 | 首次 PR 后 |
| P2 | 完整报告来源索引 | 增强人工审计 | renderer、models | snapshot/结构断言 | 低 | 首次 PR 后 |
| P3 | Wireless PHY Profile | 领域差异化 | profiles/evals | 领域案例集 | 高 | 不适合当前 PR |
| P3 | Transfer Profile | 可迁移性分析 | profiles/evals | held-out 校准 | 高 | 不适合当前 PR |
| P3 | 受控代码执行 | 真正 Level 2 | sandbox/runtime | 安全评测 | 极高 | 不适合当前 PR |

首次 push 前的数值 P0 和真实 Hy3 E2E 已完成。接下来最值得完成的三个优化：

1. 在第二个 MCP 客户端完成 5 Tool 发现和至少一次确定性比较调用。
2. 增加 dataset/split/scenario 分组约束，至少在无法安全聚合时明确拒绝。
3. 增加证据不足、设置不一致和 artifact 混用的端到端合成案例，证明系统会 abstain。

## 24. 两个未来细分方向

两个方向共享 Evidence Audit Core，不拆成两个 Server。

### 24.1 Research Reproduction Audit

目标：面向科研论文，分析局部 Claim、实验设计、统计报告、独立复现支持和证据缺口。

边界：

- 不用影响因子作为核心标签。
- 不把论文整体标为高质量或低质量。
- 不声称自动检测造假。
- ground truth 落在局部事实、数值、证据关系和应否拒答。

优先级：P3；不阻塞当前 PR。

### 24.2 Technology Transfer Assessment

目标：面向专利调研、开源方案和工程选型，分析可借鉴程度、依赖条件、资源要求、许可风险和迁移障碍。

边界：

- 没有目标上下文和实测数据时，只能输出条件性可行性和风险，不能精确预测性能。
- 专利法律状态和侵权判断不属于当前模型的可靠结论范围。

优先级：P3；不阻塞当前 PR。

## 25. Wireless PHY Domain Profile

未来通信物理层 Profile 可关注：

- SNR/Eb/N0、BER/BLER、吞吐率、频谱效率和时延的单位及方向。
- dB 与 linear 的显式变换。
- 信道模型、调制编码、带宽、天线数、用户数、移动速度和 CSI 假设。
- Monte Carlo trial、随机信道 realization、seed 和置信区间。
- 仿真与原型实测的证据等级区别。
- baseline 的复杂度、反馈开销、训练预算和可获得 CSI 是否公平。

该 Profile 必须建立独立的术语表、指标注册表和案例校准集后再进入实现。优先级 P3，不适合当前 PR。

## 26. Context-Aware Transfer Feasibility Analysis

未来流程：

```text
源论文/开源方案 + 原始实验条件 + 目标项目背景
  -> 条件差异
  -> 假设失效
  -> 可复用组件
  -> 必需改造
  -> 风险和验证计划
```

应输出条件性结论，例如“在相同带宽和 CSI 假设下可尝试”，而不是无数据的性能点预测。必须保留源条件、目标条件、
失效假设和所需实验。优先级 P3，不适合当前 PR。

## 27. Claim-Evidence-Result Graph

当前已实现：

- Claim、Experiment、Metric、Reported Result、Reproduction Result、Reproduction Run、Artifact、Evidence Gap、
  Assessment 节点。
- reported_by、measured_by、supports、contradicts、derived_from、depends_on 等实际关系。
- 节点/边 ID、端点类型、来源闭合、确定性节点来源和聚合指标校验。
- claim evidence coverage、contradiction ratio、orphan count、source closure、setting coverage、reproduction support。

当前未实现或不成熟：

- assumption 和 project context 的实际抽取与连接。
- transfer relation 和 invalidated assumption 的完整生成。
- `partially_supports` 的业务映射。
- 独立复现实验证据覆盖率和普通来源引用覆盖率的分离。
- claim ID 跨 Tool 稳定性。

证据图是审计结构，不是因果图，也不是论文真假判定器。

## 28. 案例集与评测体系

长期案例划分：

- Development Cases：用于开发和快速回归。
- Calibration Cases：用于阈值、Rubric 和 Prompt 调整。
- Held-out Cases：调整过程中不可见，用于估计泛化。
- Demo Cases：可公开、可重复、无隐私风险。

推荐评测指标：

- 结构化输出通过率。
- 数值重算正确率。
- Source/locator 有效率。
- Artifact 混用拒绝率。
- Unsupported Assertion Rate：缺少证据却仍给出肯定结论的比例。
- Correct Abstention Rate：证据不足场景中正确拒答或降级结论的比例。

ground truth 应落在局部事实、数值、证据关系和预期行为，不把整篇论文标成高质量或低质量。

## 29. 项目安全边界

- API Key 只能由父进程或 MCP Client 私有环境注入，不写入仓库。
- `.env` 不自动加载；`.env.example` 和 `.mcp.json` 只能放占位符。
- 输入受 allowed roots、文件类型、文件大小和总字符数限制。
- artifact 只能从 workspace 读取。
- 不执行输入文档中的命令，不使用 `shell=True`，不加载 pickle。
- 不自动安装第三方项目依赖，不执行任意用户代码。
- 发送给远程 Hy3 的片段可能包含论文或实验数据，用户必须先确认数据合规性。
- Prompt Injection 只能缓解，不能承诺完全消除；高风险动作由本地确定性代码控制。
- Markdown 报告只用于审计辅助，不是学术不端、法律或录用决策工具。

## 30. 当前不应扩展的功能

- 多 Agent 编排
- 数据库、向量库或外部搜索平台
- Web UI
- 自动下载和执行第三方仓库
- 自动训练、推理或大规模 benchmark
- 自动 OCR/GROBID/Docling 管线
- 影响因子或期刊等级评分
- 论文整体“含金量”标签
- 自动造假检测
- 无实测数据的迁移性能预测

这些扩展会分散首次 PR 的基础闭环和交付证据。

## 31. README 和 PR 叙事

README 首页应先说明当前可验证的 5 Tool 闭环、Hy3/Python 分工和安全边界，再说明未来路线。推荐叙事：

> Hy3 ReproScope 使用 Hy3 提取论文主张、实验设置和指标语义，再由 Python 对本地实验结果执行确定性统计、差异计算、
> 证据验证、固定量表聚合和 Markdown 报告生成。它不自动判断论文真假，也不执行第三方代码。

PR 应展示：

- 5 个 Tool 及参数 Schema。
- 当前 0.4.0 的真实 Hy3 调用。
- 一个完整合成案例和确定性数值。
- 两个 MCP Client 的工具发现与调用。
- 安全边界、限制和验收表。

不得声称已发布 PyPI、已完成 GIF、已通过双客户端、已合并官方仓库或已支持未来 Profile，除非已有对应证据。

## 32. 下一阶段唯一任务

数值边界和真实 Hy3 E2E 已完成。下一阶段只做“首次 Draft PR 的可复现交付证据”，不扩展新业务：

1. 在 Cursor 或 Cline 完成第二客户端验证。
2. 记录客户端版本、5 Tool 列表、一次真实调用和脱敏截图。
3. 录制短 GIF，展示 Tool 发现、指标比较和报告工件。
4. 将验证矩阵与正式 README 的客观状态同步。
5. Draft PR 后再决定是否进入分组统计和单位契约。

## 33. 关键决策记录

### D-001

决策：使用一个共享 Evidence Audit Core，而不是两个独立 Server。
状态：Accepted
原因：避免重复代码和产品范围分裂。

### D-002

决策：Hy3 负责语义理解，Python 负责确定性计算。
状态：Accepted
原因：降低模型直接生成数值和血缘信息的风险。

### D-003

决策：不将期刊影响因子作为论文可靠性评分核心。
状态：Accepted
原因：影响因子不能替代局部实验和证据审计。

### D-004

决策：不把“代码材料读取”包装为“完整代码复现”。
状态：Accepted
原因：当前没有仓库扫描、静态条件提取或受控执行。

### D-005

决策：当前首次提交优先完成基础实验复现闭环。
状态：Accepted
原因：满足 Issue 的 MCP/Hy3 核心要求，并控制交付范围。

### D-006

决策：unknown 不作为零分，证据不足维度从加权均值排除。
状态：Accepted
原因：避免缺失证据被误解释为负面事实。

### D-007

决策：Claim-Evidence-Result Graph 由本地代码从已验证 artifact 构建。
状态：Accepted
原因：图结构和覆盖指标需要可重复验证。

### D-008

决策：不声称自动检测学术造假或自动判定论文含金量。
状态：Accepted
原因：当前证据和模型能力不足以支持这种高风险结论。

### D-009

决策：Research、Transfer 和 Wireless PHY 作为后续 Profile，共享核心 Schema。
状态：Accepted
原因：保留差异化方向，同时不阻塞当前 PR。

### D-010

决策：案例 ground truth 聚焦局部事实、数值、证据关系和预期拒答行为。
状态：Accepted
原因：避免建立不可验证的论文整体质量标签。

## 34. 术语表

| 术语 | 含义 |
| --- | --- |
| Claim | 论文或技术材料中的可审计主张 |
| Evidence | 带 source ID、locator 和来源哈希的支持材料 |
| Result | 论文报告值或本地复现实验值 |
| Reproduction | 在当前版本中主要指对已有实验结果的分析，不指自动执行代码 |
| Audit | 对主张、结果、设置、来源和不确定性的可追溯审查 |
| Transfer | 把方法迁移到新背景时的条件、风险和验证计划 |
| SourceReference | 来源路径、类型、SHA-256 和局部定位信息 |
| Artifact | Tool 输出的结构化 JSON 或 Markdown 文件 |
| Artifact lineage | artifact 与来源、上游 run 和父 artifact 的关系 |
| Deterministically derived | 由本地固定代码从已记录输入计算得到 |
| Inferred | 依赖模型或人工语义判断得到 |
| Unknown | 证据不足，不能可靠评估 |
| Rubric coverage | 固定量表中具有有效 score 的权重总和 |
| Evidence coverage | 当前实现中，具有 citation 的已评分维度权重总和 |
| Abstention | 证据不足时拒绝评分、拒绝映射或降低结论强度 |
| UAR | Unsupported Assertion Rate，无支持断言率 |
| CAR | Correct Abstention Rate，正确拒答率 |
