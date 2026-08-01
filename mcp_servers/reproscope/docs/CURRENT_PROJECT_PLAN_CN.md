# Hy3 ReproScope 当前方案完整备份

> 备份日期：2026-07-31
> 最后复核：2026-08-01
> 审计版本：`hy3-reproscope-mcp 0.15.0` 候选版
> 本地分支：`feat/hy3-reproscope-mcp`
> 目标分支：`Tencent-Hunyuan/Hy3:rhinobird2026`
> 文档性质：当前实现、验证证据、能力边界和长期决策的恢复基线，不代表最终 PR 已完成。

## 当前权威状态（2026-08-01）

- 本轮提交前基线为本地 `b4691dd`、Fork 远端 `45e5baf`；本轮代码、客户端证据和 CI 修复按独立提交收口。
- 当前源码门禁为 pytest 269 项、Ruff lint/format、论文离线 49/49、迁移离线 67/67、lockfile 50 包/663 哈希、
  module/console stdio 双入口各发现 10 个 Tool。
- 最终候选 wheel SHA-256 为 `76A3F8C05D40031F81E97FB3538E8B595F7B6BD86CA9B1C3CC6657F3083A32F3`；
  sdist 哈希只由发布门禁输出，不回写随 sdist 分发的本文档，避免自引用。
- Fork 远端旧提交 `45e5baf` 的 CI 失败已修复；最终证据提交 `36253a6` 的 ReproScope CI run `30689787695` 在
  Linux 3.11/3.12/3.13、Windows 3.11 和 macOS 3.11 五项全绿。此后本地 README/证据更新尚未 push，需等待新 CI 并重新同步 PR #187。
- 最近完成在线验证的 `3C940...` wheel 已获合成输入外发授权，并完成论文、迁移与 ISAC 三条真实 Hy3 链；
  最终 README、演示、JSON 容错和分发门禁收口后的候选为 `76A3F8...`；其本地安装与双入口 stdio 已验证，精确在线 Hy3 重复未执行。
  脱敏汇总覆盖 13 个 completed run、28 个独立 hash 校验 artifact；一次 HTTP 200 空 completion 失败 run 单独保留，ISAC 有界重试通过。
- CodeBuddy 已有当前十步调用证据和最终 MP4；Visual Studio Code 1.131.0 已用运行时代码等价的前一构建 wheel 完成
  `repository_8246ee4f34e0` 静态审计调用并保存机器可校验哈希。精确新 wheel 的 GUI 复核仍是严格发布复核项；领域专家标注属于非阻塞科研校准。
- 最终演示已归档为 `docs/assets/demo-0.15.0-codebuddy-mcp.mp4`；该录屏展示错误路径/血缘被拒绝及迁移报告成功生成，
  但包含本机路径且未展示论文报告成功，因此只支撑真实 MCP 报告调用和恢复结论。

## 1. 项目背景

Hy3 ReproScope 是腾讯犀牛鸟 2026 实战 Issue “Build an MCP Server powered by Hy3”的参赛实现。项目以本地
stdio MCP Server 的形式向 CodeBuddy、WorkBuddy、Cursor、Cline 等 MCP Client 暴露科研复现审计工具，内部通过
OpenAI-compatible API 调用 Hy3。

项目试图解决的问题不是自动判断论文真假，而是把论文或技术文档、复现实验结果、配置和日志组织成可追溯的分析链：

```text
论文材料 -> 主张与实验设置 -> 本地结果 -> 指标对齐 -> 确定性统计
        -> 差异与证据分析 -> 可靠性量表 -> 证据图 -> 审计报告
```

当前参赛版本已完成“实验复现证据分析”和“通用技术方案迁移评估”两条基础闭环，以及有界、只读的 Python
仓库静态审计。仓库审计工件可作为两条主链的可选证据。0.15.0 候选版还实现了实验性 ISAC 物理层 Profile；它是
通用审查上的建议性可选层，不参与通用评分。MCP 仓库审计仍保持静态只读；独立受控执行 API 仅在显式启用、
命令白名单和外部 `bubblewrap`/`sandbox-exec` 存在时运行，Windows 及无沙箱环境 fail-closed。

## 2. Git 与开源提交目标

### 2.1 仓库关系

| 角色 | 地址或分支 |
| --- | --- |
| 用户 Fork | `https://github.com/Cetaceos/Hy3.git` |
| 官方仓库 | `https://github.com/Tencent-Hunyuan/Hy3.git` |
| 本地功能分支 | `feat/hy3-reproscope-mcp` |
| 官方目标分支 | `rhinobird2026` |
| 最终 PR | `Cetaceos/Hy3:feat/hy3-reproscope-mcp` -> `Tencent-Hunyuan/Hy3:rhinobird2026` |

### 2.2 2026-07-22 历史状态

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

### 2.3 2026-08-01 当前状态

- 官方 PR 为 [#187](https://github.com/Tencent-Hunyuan/Hy3/pull/187)，base 是 `rhinobird2026`，当前 Open、非 Draft。
- 本地与 Fork 分支 HEAD 均为 `d968dee`；相对官方目标分支 ahead 43、behind 0。
- PR 正文已同步 0.15.0 十工具、两条端到端流程、静态仓库审计和实验性 ISAC Profile。
- 当前远端 HEAD 的 Linux 3.11/3.12/3.13、Windows 3.11 和 macOS 3.11 CI 全部成功，暂无评审评论。
- README 精简和当前 wheel 证据重绑定仍在本地工作树；提交推送后必须等待新 HEAD 的 CI，不能沿用旧提交结论。

### 2.4 提交原则

- 不改写现有 11 个提交，除非后续明确决定进行历史整理。
- 后续改动按可运行的依赖关系形成新提交；未经用户明确授权不执行 commit、push 或远端 PR 修改。
- 最终 PR 的 base 必须是 `Tencent-Hunyuan/Hy3:rhinobird2026`，不能误选 `main`。
- `.env`、密钥、虚拟环境、缓存、构建目录、私有论文、私有日志、临时 artifact、客户端私人配置和 IDE 私有配置
  不得进入提交。

## 3. 当前项目定位

当前最准确的一句话定位是：

> Hy3 ReproScope 是一个基于 MCP 和 Hy3 的科研证据审计 Server，提供论文复现审查与技术方案迁移评估。Hy3
> 负责语义理解，Python 负责确定性文件校验、统计计算、证据血缘、评分聚合和报告生成。

当前版本不执行或自动复现第三方代码。论文工作流评估“当前材料对复现可靠性和实验严谨度结论的支持程度”；迁移
工作流评估“源方案在给定目标背景下的条件化可行性”。两者都不是论文真伪、创新性、录用价值、学术不端或法律判定。

## 4. 当前核心方法论

长期方法论是：

```text
Reproduce -> Audit -> Transfer
```

三个阶段的含义如下：

1. `Reproduce`：读取论文与本地结果，重算可确定计算的指标，并确认实验设置和证据是否足够。
2. `Audit`：把主张、结果、来源、缺失信息和推断关系组织成可追溯的审计链。
3. `Transfer`：在目标背景明确、证据充足时，分析方法迁移条件、复用方式、风险和验证计划；通用基础流程已实现。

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
| `hy3_client.py` | AsyncOpenAI 调用、JSON 修复 | `Hy3Client` | openai、Pydantic | Mock 合约和真实 TokenHub 0.5 E2E 已验证，在线触发两次 repair | hy3_client、在线记录 | 必需 |
| `loaders.py` | 文件解析、分段、统计摘要 | `load_sources`、Loaded 类型 | pypdf、标准库 | 核心可用，已过滤非有限数值 | loaders | 必需 |
| `repository_models.py` | 静态仓库审计 Schema | `RepositoryAuditResult` 及明细模型 | Pydantic | 已验证 | repository scanner/tool | 可选增强 |
| `repository_scanner.py` | 有界仓库发现、TOML/CFG/AST 解析和缺口生成 | `audit_repository` | tomllib、configparser、ast | 基础阶段已验证，不执行代码 | repository scanner/tool | 可选增强 |
| `metrics.py` | 均值/标准差映射结果后的差异计算 | `compute_metric_differences` | loaders、models | 零分母、未匹配 severity 和单侧/未知单位均保守处理 | metrics/tools | 必需 |
| `setting_analysis.py` | 常见实验设置提取、归一化和差异校正 | `build_setting_checks`、`reconcile_setting_differences` | loaders、models | 七类设置已覆盖，复杂配置仍有限制 | setting_analysis/tools/workflow | 必需 |
| `models.py` | 严格 Pydantic Schema | Source、Tool Result、Graph 模型 | Pydantic | 已验证，部分未来类型未落地 | models | 必需 |
| `prompts.py` | 结构化 Prompt 和注入缓解指令 | `build_structured_messages` | JSON、Pydantic | 已实现，不能视为绝对防护 | 间接覆盖 | 必需 |
| `rubric.py` | 固定权重、unknown-aware 聚合 | `normalize_score`、`rubric_payload` | models | 可用，仍有语义边界 | rubric/tools | 必需 |
| `lineage.py` | 来源、父 artifact 和筛选口径匹配 | score/report/graph lineage validators | models | 来源、直接父级和报告 manifest 可用 | report/tools/graph | 必需 |
| `evidence_graph.py` | 确定性证据图构建和图校验 | `build_graph`、`validate_evidence_graph` | models、errors | 已验证但仍属早期版本 | evidence_graph | 可选增强 |
| `renderer.py` | 确定性 Markdown 布局 | `render_markdown_report` | models | 已验证，语义内容仍来自 Hy3 | report | 必需 |
| `workspace.py` | 允许目录、大小限制、artifact I/O 和运行生命周期 | `Workspace`、`RunManifestWriter`、SHA-256 helpers | pathlib、hashlib | 已验证 | loaders/report/tools | 必需 |
| `tools.py` | 10 个 MCP Tool 和业务编排 | `register_tools` 及业务函数 | 全部核心模块 | 两条基础闭环和静态仓库审计已实现 | tools/server/stdio | 必需 |
| `evaluation.py` | 无 Key 的五工具响应回放、多案例聚合和拒答评测 | `run_offline_evaluation`、`run_offline_evaluation_suite` | tools、workspace、Pydantic | 2/2 案例、49/49 检查通过 | offline evaluation | 必需 |
| `transfer_evaluation.py` | 无 Key 的四工具迁移回放、证据图、条件状态和拒答评测 | `run_transfer_offline_evaluation`、suite | transfer tools、workspace | 2/2 案例、67/67 检查通过 | transfer evaluation | 必需 |
| `errors.py` | 安全领域错误类型 | `ReproScopeError` 子类 | 标准库 | 类型齐全，部分未使用 | 间接覆盖 | 非阻塞 |
| `tests/` | 单元、服务、stdio、双离线评测和打包前回归 | pytest cases | pytest、MCP ClientSession | 269 项通过 | 自身 | 必需 |

## 6. 当前 MCP Tools

| Tool | 输入 | 核心输出 | Hy3 调用 | 当前状态 |
| --- | --- | --- | --- | --- |
| `reproscope_extract_claims` | 论文/说明文件、focus | Claim、设置、缺失项、引用 | 是 | 真实 TokenHub 0.4 E2E 已通过 |
| `reproscope_compare_results` | 论文、复现结果、metric hints | 指标映射、差异、设置差异 | 是 | 真实 E2E 已通过；分组筛选和逐组统计已回归验证 |
| `reproscope_score_paper` | 论文、可选复现材料、上游 artifact 和仓库审计 artifact | 六维评分、风险、建议 | 是 | 真实 E2E 已通过；评分语义需谨慎 |
| `reproscope_build_evidence_graph` | claims/comparison/score artifacts | 图节点、边和覆盖指标 | 否 | 真实工作流和单元测试均通过 |
| `reproscope_render_report` | 三个分析 artifact、可选 graph | Markdown 报告和 JSON manifest | 否 | 真实工作流和测试均通过 |
| `reproscope_extract_solution_profile` | 方案材料、分析重点 | 目标、组件、依赖、假设、资源和证据缺口 | 是 | 合成端到端评测通过 |
| `reproscope_assess_transfer` | 方案画像、目标背景和可选仓库审计 artifact | 六维迁移评分、组件决策、风险和验证计划 | 是 | 合成端到端评测通过 |
| `reproscope_build_transfer_graph` | 方案画像、迁移评估 artifacts | 源条件、目标背景、失效条件、改造、风险和验证关系 | 否 | 确定性构建与合成端到端评测通过 |
| `reproscope_render_transfer_report` | 方案画像、迁移评估、可选 transfer graph | Markdown 报告和 JSON manifest | 否 | 合成端到端评测通过 |
| `reproscope_audit_repository` | Python 仓库目录、Python 文件上限 | 依赖、入口、命令、环境变量名称、准备度指标和缺口 | 否 | 合成仓库和项目自审计通过 |

论文工作流的前三个 Tool 和迁移工作流的前两个 Tool 依赖 Hy3；两个证据图 Tool 与两个报告 Tool
使用已经存在的结构化 artifact，不再调用 Hy3。仓库审计完全由本地标准库静态解析。

## 7. 当前输入与输出

### 7.1 输入格式矩阵

| 格式 | 实际支持层级 | 确定性统计 | 定位 | 关键限制 |
| --- | --- | --- | --- | --- |
| PDF | 文本层解析 | 否 | 页码和页内行段 | 不支持 OCR；扫描 PDF 返回提示 |
| Markdown | UTF-8 文本 | 否 | 行号 | 不解析 Markdown AST |
| TXT | UTF-8 文本 | 否 | 行号 | 非 UTF-8 会失败 |
| CSV | 结构化解析 | 是，受分组和尺度契约约束 | 渲染摘要行号 | 混合实验组拒绝全表聚合；只保留前 30 行样例到摘要 |
| JSON | 语法解析；部分表格识别 | 是，特定表格形态 | 渲染摘要行号 | 只识别顶层列表或 records/results/runs/metrics 列表 |
| JSONL | 逐行 JSON 解析 | 是，字典记录 | 渲染摘要行号 | 非字典记录不进入统计 |
| YAML | 仅 UTF-8 文本 | 否 | 行号 | 未使用 PyYAML，不是结构化 YAML 解析 |
| LOG | 仅 UTF-8 文本 | 否 | 行号 | 没有专用日志 parser |
| Python/TOML/lockfile | 仅仓库审计 Tool 支持受限静态解析 | 否 | 仓库相对路径 | 不安装依赖、不执行入口；锁文件主要核对存在性 |

### 7.2 大文件和截断

- 单文件先受 `REPROSCOPE_MAX_FILE_MB` 限制，默认 50 MB。
- 进入 Prompt 的单来源文本默认最多 24000 字符，总量默认最多 120000 字符。
- 截断会写入 `[TRUNCATED]` 并产生 `SOURCE_TRUNCATED` warning，不是静默截断。
- SHA-256 对完整原始字节计算；引用定位只覆盖送入 Prompt 的片段。
- CSV、JSON 等仍可能先完整读入内存再生成摘要，字符限制不是流式内存限制。
- 仓库扫描器另设 2 MB 单文件、12 MB 总扫描字节和默认 200 个 Python 文件上限；截断会产生 warning 和缺口。

### 7.3 输出

- `extract_claims.json`
- `compare_results.json`
- `reliability_score.json`
- `evidence_graph.json`
- `reproscope_report.md`
- `report_manifest.json`
- `repository_audit.json`
- Tool 返回中的 `run_id`、`sources`、`warnings`、`artifacts` 和内容哈希

## 8. 已经实现并验证的功能

本节只列有代码和本地测试或运行证据的能力。

- FastMCP Server 可在无 API Key 时初始化并发现 10 个 Tool。
- `python -m hy3_reproscope_mcp` 可通过真实 stdio 子进程完成 initialize 和 tools/list。
- 0.15.0 隔离 wheel 环境中的模块入口和已安装控制台入口均已通过真实 stdio 冒烟测试，并发现相同 10 个 Tool。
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
- 报告列出上游 artifact 路径、文件哈希、payload 哈希和直接父级，独立 manifest 记录 Markdown 哈希。
- 仓库审计可结构化提取 Python 约束、依赖、锁文件、入口、README 安装/测试命令和环境变量名称，并忽略 `.env`。
- 仓库审计工件可选接入论文评分和迁移评估，并以精确父工件、来源清单、运行 ID 和维度证据缺口保留血缘。
- MCP 只读 Resources 已提供 server metadata、ISAC registry、校验后的 run summary 和 run manifest；恢复接口只给出
  `reuse_completed`、`restart_from_recorded_inputs` 或 `inspect_only` 建议，不自动恢复或执行。
- 实验性 ISAC Profile 已实现 Generic 默认、显式启用、保守自动检测、版本化注册表、引用校验后的输出清理、
  证据图和报告接入；描述性 calibration harness 已覆盖引用、unsupported assertion、UAR/CAR 和重复预测去重，
  所有专项发现均为建议性且不影响通用评分。
- 当前全量测试、离线评测和 0.15.0 构建结果在本节 21.2 的同版本验证表中统一记录。

## 9. 已经实现但尚未充分验证的功能

- 0.5.0 已使用腾讯云 TokenHub `hy3` 跑通 5 Tool 完整工作流，并真实触发两次 JSON repair；脱敏记录见
  `docs/LIVE_VALIDATION_0_5_CN.md`。输入仍是合成案例，不能替代真实论文和复杂 PDF 的质量评测。
- 用户提供的 CodeBuddy 与 Visual Studio Code 当前版本截图均显示 10 个 Tool；CodeBuddy 另有十步调用截图，
  VS Code 1.131.0 已用运行时代码等价的前一构建 wheel `61F776...` 完成静态审计 Tool 调用；最终候选 wheel
  `76A3F8...` 已通过自动 stdio 双入口验证，但 GUI 与在线 Hy3 精确重复未执行。脱敏事实见 `docs/CLIENT_VALIDATION_CN.md`。
- 0.15.0 论文五工具链、迁移四工具链和 ISAC 显式/自动激活三案例均已使用最近在线候选 `3C940...` 完成
  真实 Hy3 调用；run ID、artifact hash、汇总哈希与历史重试边界见 `docs/LIVE_VALIDATION_0_15_CN.md`。
- GitHub Actions workflow 已编写。远端 `45e5baf` 的 CI #8 暴露的校准 Schema 不一致已修复；最终证据 run
  `30689787695` 在 Linux/Windows/macOS 五任务矩阵全绿，手动 live job 按设计未在普通 push 运行。
- PDF 空文本/OCR 提示有测试；真实复杂论文 PDF、跨栏 PDF 和公式表格抽取质量缺少评测。
- 0.15.0 ISAC Profile 有合成正例和证据不足 fixture，并新增显式 Evidence Card 驱动的合成描述性校准 harness；真实 Hy3 显式/自动激活已完成一次，领域专家复核、真实 Calibration 和 held-out 校准仍未完成。
- 0.15.0 十工具在 CodeBuddy 与 Visual Studio Code 的发现已由当前截图证明；CodeBuddy 有当前十步调用证据和最终
  MP4，Visual Studio Code 有前一构建 wheel 的 completed run、artifact content/payload hash 和机器校验索引。
  精确新 wheel 的 GUI 复核不由现有录屏证明。

## 10. 已经实现但仍不成熟的功能

- 指标列由 Hy3 进行语义映射，Python 使用 alias registry 检查已知指标冲突，并验证分组与尺度。
- 混合 dataset/split/scenario/method 会拒绝全表聚合；`group_filters` 可选择单组，`group_by` 可在 100 个候选组合上输出逐组统计；同一映射至少两个有效分组时会生成描述性的跨组稳定性摘要。
- epochs、optimizer、learning rate、batch size、weight decay、scheduler 和显式 seed 已由本地注册表提取并核对；复杂嵌套配置、自定义别名和含糊语句仍可能无法识别。
- percentage 与 fraction 支持安全换算；linear 与 dB 不自动换算，复杂领域单位仍需人工复核。
- 全局和逐组指标会记录总行数、有效数值、缺失值、非数值、非有限值和有效比例；存在排除值时会生成独立 warning，但不会自动改变评分。
- paper value 为零时相对差保持 `None`，severity 重置为 `unknown`，并产生
  `RELATIVE_DELTA_UNDEFINED` warning。
- `higher_is_better` 被保留但未参与结论或严重度的本地计算。
- 论文证据图已使用互斥的 `supports`、`partially_supports` 和 `contradicts` 三态 Claim 关系；迁移证据图已生成
- comparison 会在本地清洗三态关系后计算 Claim 判定覆盖率，并按原始顺序保留未判定 Claim ID；该诊断不改变评分
  assumption、project context、组件迁移、失效条件、改造、风险和验证关系。两类图都不是因果图。
- 论文图已分别计算综合 Claim 覆盖、直接来源覆盖和复现评估覆盖；复现评估覆盖仍不验证复现者身份或实验独立性。
- Prompt 中有注入缓解指令，但这不是形式化隔离，README 不应承诺绝对阻止 Prompt Injection。
- Renderer 布局确定，但其中的摘要、解释和建议仍来自 Hy3，因此应称为混合报告。
- 仓库审计只覆盖根目录常见 Python 元数据和有界 AST 扫描；复杂构建系统、动态依赖、容器和硬件条件仍需人工复核。

## 11. 部分实现的功能

- EvidenceKind：图节点和边区分 observed、deterministically_derived、inferred、unknown；上游每个 Claim、设置、评分字段
  尚未形成完整 EvidenceKind 链。`computed` 和 `speculative` 目前几乎未进入实际构建流程。
- Artifact lineage：当前 Schema 1.21 JSON 工件包含规范化 payload 哈希，并记录直接父工件的角色、run ID、路径和文件哈希；启用 Profile 的工件还记录 Profile 版本和注册表哈希。
- Run lineage：comparison、score、graph 和 report 保存直接父工件关系；每个 Tool 运行还记录带状态历史、来源、父工件、输出和脱敏错误的统一 manifest。
- 代码材料读取：普通论文 Tool 仍只把说明文件当文本；独立仓库审计 Tool 可静态解析 `.py`、`pyproject.toml`、
  `setup.cfg`、requirements、Conda 环境和常见 lockfile，但不执行代码。
- 报告来源索引：包含 source ID、上游 artifact 路径、文件与 payload SHA-256、Schema、直接父级和 run ID。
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

- P1：已完成混合分组拒绝、`group_filters` 显式单组筛选、有界 `group_by` 自动逐组统计和描述性跨组稳定性摘要。
- P1：已完成 metric alias registry 和基础尺度契约，覆盖 percentage、fraction、linear、dB。
- P1：已完成 comparison 可选接收 claims artifact，并由本地代码稳定支持/冲突关系的 claim ID。
- P1：已补充证据不足、设置不一致、artifact 混用拒绝和零分母端到端合成案例。
- P1：已完成 JSON artifact payload 哈希和精确父 artifact lineage。
- P1：已完成七类常见实验设置的确定性提取、归一化、match/mismatch/ambiguous 状态和模型输出校正。
- P1：已完成通用 Technology Transfer 工作流，包括方案画像、目标背景迁移评估、固定量表和本地报告。
- P1：修订正式 README 的 Prompt Injection 绝对化表述。
- P2：已完成基础只读代码复现条件审计，不执行代码。
- P2：更明确的 evidence coverage 定义和报告来源索引。

## 14. 长期可扩展功能

- Research Reproduction Profile 的进一步领域校准
- ISAC/Wireless PHY Profile 的真实领域案例集与 held-out 校准
- Technology Transfer 领域校准集与专项 Profile
- 领域指标注册表和校准集
- Development / Calibration / Held-out / Demo Cases
- 真实专家标注驱动的 Unsupported Assertion Rate、Correct Abstention Rate 和 held-out 校准
- 可选的受控执行方案；只有建立独立安全模型后才考虑

这些方向不属于 0.15.0 的已验证基础流程，需在后续版本独立设计和验证。0.15.0 只包含实验性 ISAC 可选层，
不应把它描述为已经完成真实领域校准。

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

当前达到基础“Level 0 静态复现条件审计”，但不达到 Level 1 执行验证：

- `reproscope_audit_repository` 接收受 `REPROSCOPE_ALLOWED_ROOTS` 约束的仓库目录。
- 可结构化解析根目录 `pyproject.toml`、`setup.cfg`、requirements、Conda 环境文件和常见 lockfile 信号。
- 可从 README shell 代码块提取受限安装/测试命令，并使用 AST 提取 Python main guard 和环境变量名称。
- `.env` 内容不进入扫描；只读取 `.env.example` 中的变量名，不输出其中的值。
- 扫描受符号链接、文件数量、单文件大小和总字节限制，截断会显式报告。
- 不安装依赖，不运行入口、测试、训练或评估命令，不验证 checkpoint、硬件可用性和环境实际可重建性。
- 不创建第三方执行沙箱，也不记录第三方代码的真实运行环境。

因此当前仍不能称为“自动代码复现”。准确表述是：

> 当前版本支持有界、只读、确定性的 Python 仓库复现条件审计，并输出可追溯的声明信息和缺口；它不执行或验证
> 第三方代码，不能证明依赖可安装、命令可运行或实验可复现。

## 17. Hy3 与 Python 的职责分工

| Hy3 负责 | Python 负责 |
| --- | --- |
| 识别论文主张、设置和缺失项 | 文件路径、大小和 UTF-8 校验 |
| 理解指标语义并提出列映射 | 检查列是否真实存在 |
| 解释差异可能原因 | 计算 mean、sample stddev、count、delta |
| 给出 Rubric 维度的证据化初始评分 | 重建固定维度、权重、总分和 band |
| 生成风险、建议和不确定性叙述 | 校验 citation、source hash 和 lineage |
| 判断文本中的支持、冲突和缺失语义 | 构建和校验证据图、渲染 Markdown |
| 无 | 静态解析仓库元数据、Python AST、README 命令和环境变量名称 |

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
- Schema 1.6 及以上 JSON artifact 内嵌规范化 payload SHA-256，读取时自动复核。
- comparison、score 和 graph 保存直接父 artifact 的角色、run ID、路径、文件哈希和 payload 哈希。
- graph/report 会核对调用方实际传入的父 artifact 与记录值是否完全一致，拒绝同源不同 run 混用。
- artifact 使用稳定 UTF-8 字节写入，避免 Windows 与 Unix 换行差异造成哈希不一致。

### 已实现与剩余边界

- `run_manifest.json` 已贯穿十个 Tool 的 created、running、completed 和 failed 状态；进程被强制终止时可能停留在 running。
- 报告级 `report_manifest.json` 已记录输入审计索引和 Markdown 文件哈希；它不自引用，因此自身文件哈希仍由 Tool 返回值提供。
- 当前哈希用于完整性和 lineage 校验，不提供数字签名、作者身份认证或对主动重算哈希攻击的防护。

因此当前已具备来源级和直接父工件级 lineage，但不是带签名的不可抵赖 provenance 系统。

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
- `evals/synthetic_reproduction.json`：完整五工具工作流的 Hy3 响应回放、输入和预期不变量。
- `evals/synthetic_insufficient_evidence.json`：证据覆盖不足时必须拒绝总分的五工具回放案例。
- `evals/synthetic_transfer.json`：通用方案迁移四工具工作流、证据图和条件化决策不变量。
- `evals/synthetic_transfer_insufficient_evidence.json`：目标背景不足时必须拒绝迁移总分的案例。
- `evals/synthetic_isac_profile.json`：ISAC 自动激活、注册表边界、无引用观测清理和建议性规则归一化案例。
- `evals/synthetic_isac_insufficient_evidence.json`：雷达单领域材料显式启用 ISAC 时的提示、分类降级和全规则 unknown 案例。
- `examples/sample_isac_paper.md` 与 `examples/sample_radar_note.md`：公开、合成的 ISAC 正例和雷达单领域负例。
- `evals/offline_evaluation.schema.json`：单案例机器可读评测结果的 JSON Schema。
- `evals/offline_evaluation_suite.schema.json`：多案例汇总结果与 Correct Abstention Rate 的 JSON Schema。

这些材料不对应真实论文，可以用于演示，不构成真实 Hy3 质量评测集。

### 21.2 自动测试

2026-08-01 的 0.15.0 候选发布门禁结果。直接 Hy3 论文/迁移/ISAC 历史证据已记录；最新候选在线 Hy3
不包含在本表的“通过”结论中，远端跨平台 CI 已单独通过：

| 验证 | 结果 | 性质 |
| --- | --- | --- |
| `pip install -e ".[dev]"` | 通过 | 本地开发安装 |
| `ruff check src tests scripts` | 通过 | 静态检查 |
| `ruff format --check .` | 78 个 Python 文件已格式化 | 格式检查 |
| `pytest -q` | 269 项通过 | 单元、两条 Tool 工作流、仓库审计、ISAC、逐组统计、Claim 判定覆盖、分层图覆盖、双离线评测与 MCP 回归，以及隔离 live 启动器白名单、超时、artifact 类型和持久 workspace 回归 |
| `python scripts/run_offline_eval.py` | 2/2 cases、49/49 checks、CAR=1.0 | 无 Key 的五工具验收基线 |
| `python scripts/run_transfer_offline_eval.py` | 2/2 cases、67/67 checks、CAR=1.0 | 无 Key 的四工具迁移基线 |
| `python -m build --no-isolation` | 最终候选 0.15.0 wheel/sdist 构建通过；wheel `76A3F8C05D40031F81E97FB3538E8B595F7B6BD86CA9B1C3CC6657F3083A32F3` | `scripts/check_distribution.py` 通过；MP4 未进入 wheel/sdist；最近在线候选 `3C940...` 已完成三链；不把 sdist 自身哈希回写到随 sdist 分发的证据文档 |
| Quick Start 隔离环境安装 | 新 wheel 强制重装通过，`pip check` 无损坏依赖 | 验证 README 的 pip 安装路径；无需 npm 包 |
| 安装环境 `pip check` | 通过，无损坏依赖 | 依赖一致性 |
| 安装环境 Tool discovery | module 与 console script 双入口各发现 10 个 Tool | 从最终候选安装验证 MCP Schema |
| stdio 模块入口与控制台入口 | 两个入口均完成真实 `initialize` 和 `tools/list`，各发现相同 10 个 Tool | MCP 协议回归 |
| ReproScope 自仓库静态审计 | 83 files、60 dependencies、13 entrypoints、19 env names、lockfile present、0 gaps、0 warnings | VS Code 前一构建 wheel 调用；未执行仓库代码，扫描未截断，下载哈希覆盖率 1.0；精确 `76A3F8...` 自动 stdio 已通过，GUI 未重复 |
| GitHub Actions run `30689787695` | Linux 3.11/3.12/3.13、Windows 3.11、macOS 3.11 五项成功 | 提交 `36253a6` 的 push CI；protected live job 按设计跳过 |

早期一个内联 stdio 命令曾因 PowerShell 引号解析失败；该命令编写问题现已由独立 `scripts/stdio_smoke.py`
取代，并已从隔离 wheel 环境对模块入口和 console script 分别验证成功。

### 21.3 已覆盖的边界案例

- dataset/split/scenario/method 混合时拒绝全表聚合。
- 证据严重不足时不生成总分，并在最终报告保留 abstention 和 warning。
- 已识别的实验设置差异能够贯穿 comparison、score 和最终报告。
- score 与同源但不同 comparison run 组合时由精确父 artifact lineage 拒绝。
- paper value 为零时，相对差异和严重度在最终报告中保持 unknown。
- 仓库路径越界、损坏 TOML、Python 文件数截断和 `.env` 排除均有回归测试。
- Generic 默认、雷达单领域不自动激活 ISAC、显式 ISAC 证据不足提示、未知注册项剔除、无引用分类/观测降级、
  12 条风险规则补齐、Profile 哈希、证据图和报告接入均有回归测试。

以上端到端案例使用确定性 Hy3 fixture，验证本地编排、重算、降级、lineage 和报告行为，不代表真实模型质量评测。
离线评测结果可通过 `--output` 保存，并由仓库内 JSON Schema 约束；CI 会在 Python 3.11、3.12、3.13 上执行该评测。

### 21.4 当前缺少的案例

- 更大规模、更多真实数据格式组合下的逐组统计和跨组稳定性校准。
- 更复杂的单位换算和领域指标口径。
- 更复杂的嵌套配置、自定义设置别名和单位化设置值。
- 0.15.0 真实 Hy3 的迁移和显式/自动 ISAC 激活案例已各完成一次；仍需按发布要求重复关键运行并在 GUI 中复核。
- 最终 CodeBuddy MP4 已完成；它覆盖报告 Tool、血缘拒绝和迁移报告成功，不覆盖论文报告成功或精确新 wheel 的完整在线重复。
- ISAC 真实领域校准、专家复核和 held-out 案例；不阻塞实验性 Profile 发布，但限制对外声明。

当前论文链的 run ID、artifact hash 和结果见 `docs/LIVE_VALIDATION_0_15_CN.md`。公开论文候选元数据见
`evals/isac_public_candidate_cases.json`；它们是待专家复核的工程候选，不是校准 ground truth。

## 22. 已知问题和技术债务

| ID | 问题 | 影响 | 优先级 |
| --- | --- | --- | --- |
| T-001 | NaN/Inf 未过滤 | 已修复：过滤并记录忽略数量 | Closed |
| T-002 | paper value 为零时 severity 可能保留 Hy3 值 | 已修复：相对差为空且 severity=unknown | Closed |
| T-003 | 逐组统计有组合上限 | 已支持 CSV/JSON/JSONL 和常见别名；超过 100 个候选组合需先筛选 | P1 Boundary |
| T-004 | 基础单位/尺度契约 | 已支持 percentage/fraction 安全换算并拒绝 linear/dB 自动转换；复杂单位仍待扩展 | P1 Partial |
| T-005 | Claim ID 跨 extract/compare 关联 | 可选 claims artifact、来源校验和本地 ID 清理已完成 | Closed |
| T-006 | artifact 自身哈希和父 run lineage 不完整 | 已加入 payload 完整性校验和精确父 artifact 引用 | Closed |
| T-007 | EvidenceKind 未贯穿全部字段 | 证据语义不完整 | P2 |
| T-008 | YAML/日志仅按文本读取 | 已增加 PyYAML 安全解析、拒绝 alias/custom tag、嵌套 scalar flatten 和有界 key-value 日志摘要；任意 YAML 语义仍需人工复核 | P1 Partial |
| T-009 | Prompt Injection 只有缓解措施 | 已增加 best-effort 信号、quoted-data 边界和冲突降级；空信号不是 clearance，不能承诺绝对防护 | P1 Boundary |
| T-010 | 部分 error 和 RunManifest 未使用 | RunManifest 已接入十个 Tool；少数预留 error 仍未使用 | Closed |
| T-011 | 报告不列全部 artifact 路径与哈希 | 已加入报告审计索引和独立 manifest | Closed |
| T-012 | CI workflow 远端运行证据 | 已有 Linux/Windows/macOS 五任务全绿记录；每个新提交仍需等待对应 CI | Closed / recurring gate |
| T-013 | 确定性设置注册表覆盖有限 | 自定义配置键和复杂自然语言仍依赖 Hy3 或人工复核 | P1 Partial |
| T-014 | 仓库审计不执行安装或运行验证 | 即使有 lockfile，审计仍只证明声明条件与静态信号，execution preflight 也只拒绝并记录摘要，不能证明命令可运行 | P2 Boundary |

## 23. P0-P3 路线图

| 优先级 | 工作 | 收益 | 主要文件 | 测试 | 风险 | 是否适合当前 PR |
| --- | --- | --- | --- | --- | --- | --- |
| P0 | 过滤非有限数值 | 防止崩溃和 NaN 污染 | loaders、tests | CSV/JSON/JSONL NaN/Inf | 低 | 已完成 |
| P0 | 零分母 severity 归 unknown | 消除伪确定结论 | metrics、models、tests | paper=0 边界 | 低 | 已完成 |
| P1 | 分组统计与实验键约束 | 混合聚合拒绝、单组筛选和有界逐组统计均已完成 | loaders、metrics、models、tools、renderer、graph | 三类结构化格式、别名、联合分组、组合上限 | 中 | 已完成 |
| P1 | metric alias 和单位契约 | 基础 registry 与四类尺度契约已完成；单侧或未知专业单位会保留人工复核状态 | metric_registry、metrics、models | percentage/fraction/linear/dB | 中 | 已完成基础阶段 |
| P1 | 补齐四类 E2E 合成案例 | 证明拒答和 lineage | tests、docs | 证据不足、设置差异、跨 run 混用、零分母 | 中 | 已完成 |
| P1 | 稳定 claim ID | comparison 复用 claims artifact、清理未知/冲突 ID 并记录 claims run | tools、models、lineage | 未知 ID、重复关系、stale artifact | 中 | 已完成 |
| P1 | 父 artifact 精确 lineage | 防止同源不同 run 工件被错误组合 | tools、models、lineage、workspace | 篡改、缺失哈希、同源不同 run、旧 Schema | 中 | 已完成 |
| P1 | 确定性实验设置核对 | 减少常见设置差异完全依赖模型判断 | setting_analysis、tools、models、renderer | 等价归一化、冲突覆盖、误报删除、多值 abstain、结构化配置 | 中 | 已完成基础阶段 |
| P1 | 统一运行生命周期 manifest | 成功和失败调用均可审计 | workspace、tools、models | 状态顺序、公开错误、未知异常脱敏 | 低 | 已完成 |
| P1 | 五工具离线评测基线 | 固化完整工作流不变量并在无 Key 环境回归 | evaluation、evals、scripts、CI | 正常评分、正确拒答、49 项断言、结果 Schema 漂移 | 低 | 已完成两个基础案例 |
| P2 | 静态代码复现条件审计 | 扩展到代码材料 | repository scanner/models/tool | 仓库 fixture、自审计、路径与截断边界 | 中 | 已完成基础阶段 |
| P2 | 完整报告来源索引 | 增强人工审计 | renderer、models | manifest 完整性和结构断言 | 低 | 已完成 |
| P1 | 实验性 ISAC PHY Profile | 领域差异化 | profiles/evals/tools/renderer/graph | 合成激活、降级、注册表与报告案例；真实 Hy3 激活已验证一次 | 中 | 专家校准与客户端调用证据待补 |
| P1 | 通用 Transfer 工作流 | 可迁移性分析 | transfer models/rubric/tools/report | 合成 E2E 与后续校准 | 中 | 基础实现已完成 |
| P3 | 受控代码执行 | MCP Tool 保持 default-deny；独立 API 仅在显式 opt-in、Python 脚本白名单和外部 OS sandbox 全部满足时运行 | execution.py、security boundary | fail-closed 与外部沙箱安全评测 | 极高 | 有界 API 已实现，Windows/无沙箱拒绝 |

当前功能范围已经冻结。0.15.0 的全量测试、双离线评测、构建、包内容检查、双入口十工具 Schema、最近候选的
真实 Hy3 三链、远端跨平台 CI 和 PR 正文均已有证据。按最终递交口径仍保留以下边界：

1. `3C940...` wheel 的论文、迁移与 ISAC 在线重复已完成；13 个 run、28 个 artifact 及其哈希已固化，在线配额不再是阻塞项。
2. 最终 CodeBuddy MP4 已归档；精确新 wheel 的双客户端 GUI 与完整在线重复仍作为更严格的发布复核边界，不再作为演示文件待办。
3. 真实专家 Calibration/Held-out 属于实验性 ISAC Profile 的后续科研校准，不阻塞本次工程交付，但限制效果声明。

## 24. 已实现的两条主工作流

两个方向共享 Evidence Audit Core，不拆成两个 Server。

### 24.1 Research Reproduction Audit

目标：面向科研论文，分析局部 Claim、实验设计、统计报告、独立复现支持和证据缺口。

边界：

- 不用影响因子作为核心标签。
- 不把论文整体标为高质量或低质量。
- 不声称自动检测造假。
- ground truth 落在局部事实、数值、证据关系和应否拒答。

状态：论文主张、结果比较、固定量表、证据图和报告五工具链已实现；0.5.0 有历史真实 API 和客户端证据，
0.15.0 最近在线候选 `3C940...` 的真实 Hy3 五工具链已完成并保存脱敏 run/artifact/hash 证据；最终候选 `76A3F8...` 已通过本地门禁，未重复在线 Hy3。

### 24.2 Technology Transfer Assessment

目标：面向专利调研、开源方案和工程选型，分析可借鉴程度、依赖条件、资源要求、许可风险和迁移障碍。

边界：

- 没有目标上下文和实测数据时，只能输出条件性可行性和风险，不能精确预测性能。
- 专利法律状态和侵权判断不属于当前模型的可靠结论范围。

状态：0.6.0 起已实现通用方案画像、条件化迁移评估、迁移证据图和本地报告链；0.15.0 最近在线候选的
真实迁移链已完成，迁移图 `validated=true`；最终 CodeBuddy MP4 已归档并展示 completed 迁移报告。

## 25. 实验性 ISAC Physical-Layer Profile

0.15.0 候选版已经实现：

- `generic` 默认、`isac_phy` 显式启用和 `auto` 保守检测三种模式；雷达单领域信号不会自动激活。
- 系统类型、感知拓扑、波形、研究方法和证据等级分类。
- 24 个规范指标、28 个实验/部署假设和 12 条风险规则的版本化 JSON 注册表。
- Profile 版本、注册表版本和原始内容哈希写入分析工件与运行 manifest。
- Hy3 返回未知指标、假设或规则时由本地删除；分类、指标和假设没有当前论文有效引用时被删除或降级。
- `pass`/`risk` 强发现没有有效引用时降为 `unknown`；缺失规则以 unknown 补齐，所有发现固定
  `affects_score=false`。
- ISAC Profile 与 finding 进入现有证据图和 Markdown 报告，不建立第二套 Server 或独立总分。
- 两个仓库 fixture 覆盖自动激活正例、雷达单领域证据不足、显式启用、注册表边界和输出降级。

当前验证状态与尚未完成项：

- 最近在线候选 `3C940...` 的 0.15.0 Hy3 Profile 重复已完成：显式与 auto 正例均激活 `isac_phy`，雷达负例保持 `generic`；最终候选 `76A3F8...` 未重复在线 Hy3。
- 真实论文的领域专家复核、calibration/held-out 案例和错误率估计。
- ISAC 专用单位变换、跨论文统一 benchmark 口径和面向目标环境的专项迁移规则。

因此该 Profile 只能称为“实验性、建议性、引用受控”，不能称为已完成领域校准，也不能用于预测部署性能。

## 26. Context-Aware Transfer Feasibility Analysis

当前基础流程：

```text
源论文/开源方案 + 原始实验条件 + 目标项目背景
  -> 条件差异
  -> 假设失效
  -> 可复用组件
  -> 必需改造
  -> 风险和验证计划
```

应输出条件性结论，例如“在相同带宽和 CSI 假设下可尝试”，而不是无数据的性能点预测。必须保留源条件、目标条件、
失效假设和所需实验。0.6.0 已实现通用流程、固定六维量表、来源哈希校验、精确父工件血缘和确定性迁移证据图；
ISAC Profile 当前只接入论文主张提取和通用证据链，面向目标环境的 ISAC 专项迁移规则仍待后续补充。

## 27. Evidence Graphs

当前已实现：

- 论文图包含 Claim、Experiment、Metric、Reported Result、Reproduction Result、Reproduction Run、Artifact、
  Evidence Gap 和 Assessment 节点。
- 迁移图包含 Objective、Component、Dependency、Assumption、Resource、Project Context、Adaptation、Risk、
  Validation Step、Artifact、Evidence Gap 和 Assessment 节点。
- 两类图使用 reported_by、measured_by、supports、partially_supports、contradicts、derived_from、depends_on、invalidated_by、
  compatible_with、transferred_to、adapted_for 和 validated_by 等实际关系。
- 节点/边 ID、端点类型、来源闭合、确定性节点来源和聚合指标校验。
- 论文图分别计算综合 Claim evidence coverage、直接 Claim source coverage、reproduction assessment coverage、
  contradiction ratio、orphan count、source closure、setting coverage、full support 和 partial support。
- 迁移图计算画像实体证据覆盖、假设/组件/依赖/资源评估覆盖、失效条件、迁移组件、高风险项、验证步骤和
  source closure。

当前未实现或不成熟：

- 迁移图关系来自经过校验的 Hy3 结构化 artifact，关系可审计，但其语义仍可能包含模型推断。
- 三态 Claim 关系来自经过 ID 校正的 Hy3 语义判断，关系可审计，但不属于本地事实分类。
- 复现评估覆盖不验证复现者身份和实验独立性，因此不能直接称为独立复现率。
- 领域专用迁移约束、实测性能证据和 held-out 校准集。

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

README 首页应先说明当前两条 Hy3 工作流、静态仓库审计、10 个 Tool、Hy3/Python 分工和安全边界，再说明未来路线。推荐叙事：

> Hy3 ReproScope 使用 Hy3 提取论文主张、实验设置和指标语义，再由 Python 对本地实验结果执行确定性统计、差异计算、
> 证据验证、固定量表聚合和 Markdown 报告生成。它不自动判断论文真假，也不执行第三方代码。

PR 应展示：

- 10 个 Tool 及参数 Schema。
- 0.5.0 历史真实 Hy3 五工具调用、repair 和运行生命周期证据，以及 0.15.0 当前候选的重新验证结果。
- 一个完整合成案例和确定性数值。
- 两个 MCP Client 对 0.15.0 十工具的发现、两端实际调用证据，以及最终 CodeBuddy MP4。
- 实验性 ISAC Profile 的激活、注册表、引用降级和不参与通用评分边界。
- 安全边界、限制和验收表。

不得声称已发布 PyPI、已合并官方仓库、录屏展示了论文报告成功、精确新 wheel 已完成全部在线重复或已完成 ISAC 领域校准，
除非已有对应证据。0.15.0 双客户端 Tool 发现与实际调用已有记录，最终 MP4 的证明范围以客户端证据文档为准。

## 32. 下一阶段任务

当前版本冻结为十工具 Evidence Audit Core 和一个实验性 ISAC 可选层，不再扩展新的业务 Profile：

1. 已完成混合 dataset/split/scenario/method 的不安全聚合检测与拒绝。
2. 已完成 CSV/JSON/JSONL 的 `group_filters` 显式单组筛选、有界 `group_by` 逐组统计、跨组稳定性摘要和全局/逐组数据质量诊断，并约束 compare/score 使用相同筛选口径。
3. 已完成 metric alias 和 percentage/fraction/linear/dB 基础尺度契约。
4. 已完成 comparison 复用 claims artifact 和 Claim ID 本地校验。
5. 已完成 Schema 1.21 artifact payload 哈希、跨平台稳定文件哈希、精确父 artifact lineage、Profile 版本和注册表哈希。
6. 已补齐证据不足、设置不一致、artifact 混用和零分母的端到端合成案例。
7. 已完成七类常见实验设置的确定性提取、核对和 Hy3 差异校正。
8. 已补全最终报告的 artifact 路径、哈希、父级审计索引和独立 JSON manifest。
9. 已让统一 `RunManifest` 贯穿十个 Tool 的创建、运行、完成和失败生命周期。
10. 已建立论文与迁移两组离线工作流评测，各含两个案例；论文 49 项、迁移 67 项确定性检查通过，
    Correct Abstention Rate 均为 1.0，并纳入 CI。
11. 已完成 0.5.0 真实 Hy3 五工具工作流、两次 JSON repair 和五份运行清单验证。
12. 已完成 Visual Studio Code 第二客户端的五工具发现、真实比较调用和本地工件复核。
13. 已完成迁移证据图的确定性构建、端点与指标校验、精确父工件 lineage 和报告集成。
14. 已完成有界静态仓库复现条件审计，包括目录安全、TOML/CFG/AST 解析、`.env` 排除、缺口与生命周期工件。
15. 已完成 comparison 层的三态 Claim 判定覆盖诊断，显式保留未判定 Claim，且不自动修改评分。
16. 已完成实验性 ISAC 的本地激活、版本化注册表、无证据降级、证据图/报告、合成 fixture，以及一次真实 Hy3 显式/自动激活链；专家校准和客户端调用证据待补。
17. 下一项外部验收工作是补充 CodeBuddy/Visual Studio Code 当前 wheel 的真实 Tool 调用并完成真实短 Demo 录制。
18. 提交并推送当前本地证据更新后，等待新 HEAD 的远端 CI，再同步最终验收状态和 PR 描述。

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

决策：Research 与通用 Transfer 共享核心 Schema；ISAC PHY 作为同一 Server 上的实验性、可选 Profile，
不建立独立评分，并且所有领域 finding 都不得影响通用评分。
状态：Accepted
原因：保留领域差异化，同时复用来源、lineage、图和报告约束；在真实校准不足时用建议性输出和 unknown 降级控制风险。

### D-010

决策：案例 ground truth 聚焦局部事实、数值、证据关系和预期拒答行为。
状态：Accepted
原因：避免建立不可验证的论文整体质量标签。

### D-011

决策：在尚未提供显式分组选择器时，混合实验分组的结果文件必须拒绝全表聚合。
状态：Accepted
原因：错误地合并不同 dataset、split、scenario 或 method 比暂时不给出数值结论风险更高。

### D-012

决策：只自动执行可判定的 percentage/fraction 换算，不自动执行 linear/dB 转换。
状态：Accepted
原因：dB 到 linear 的变换可能依赖功率比或幅度比，缺少指标语义时不能安全选择 10log10 或 20log10。

### D-013

决策：comparison 只有在接收并验证 claims artifact 后，才保留支持或冲突 Claim ID。
状态：Accepted
原因：没有上游 Claim 清单时，模型生成的 ID 无法证明对应当前论文和当前分析运行。

### D-014

决策：Schema 1.6 JSON artifact 使用规范化 payload 哈希检测内容修改，并使用精确父 artifact 引用约束工作流组合。
状态：Accepted
原因：来源哈希不足以区分同源不同分析运行；同时必须明确普通哈希只证明内容一致性，不提供签名或身份认证。

### D-015

决策：实验组筛选在本地结构化 loader 中先于统计计算执行，compare 和 score 必须使用完全相同的规范化筛选条件。
状态：Accepted
原因：只在 Prompt 中描述筛选条件不能保证数值口径；本地先筛选并把条件写入 artifact，才能避免模型解释与确定性统计使用不同实验组。

### D-016

决策：对注册表覆盖的常见实验设置，本地 match/mismatch/ambiguous 结果优先于 Hy3 提议的设置差异。
状态：Accepted
原因：epochs、学习率和优化器等值可以在来源中直接提取并归一化；已确定的相等关系不应被模型改写为差异，多值冲突也不应被任意选值。

### D-017

决策：报告运行输出独立 JSON manifest，记录上游审计索引和 Markdown 文件哈希，但不引用 manifest 自身。
状态：Accepted
原因：机器可读清单需要覆盖最终人读报告，同时自引用文件哈希会形成无法稳定求解的循环。

### D-018

决策：每个 Tool 运行都写入统一生命周期 manifest；未知内部异常只记录通用错误，不落盘原始诊断文本。
状态：Accepted
原因：成功与失败路径都需要可审计，同时运行记录不应成为堆栈、凭据或私有服务信息的泄漏通道。

### D-019

决策：迁移证据图由本地代码从已校验的方案画像和迁移评估 artifact 确定性构建，不再调用 Hy3。
状态：Accepted
原因：端点约束、来源闭合、父工件 lineage 和覆盖指标需要可重复校验；图中的 inferred 关系仍保持推断语义，
不能被解释为目标环境中的实测性能证据。

### D-020

决策：仓库复现条件审计保持只读和确定性，只解析受支持的元数据、README 命令与 Python AST，不执行任何发现到的内容。
状态：Accepted
原因：静态声明适合生成可追溯的准备度缺口，但在没有独立执行安全模型时，安装依赖或运行第三方入口会显著扩大攻击面；
锁文件存在、命令被记录或入口可发现也不能升级为“已成功复现”。

### D-021

决策：ISAC Profile 的注册表定义检查范围但不构成当前论文证据；分类、指标、假设和强 finding 必须经过当前来源引用校验，
否则由本地代码删除或降为 unknown。
状态：Accepted
原因：包内术语和规则只能说明“应检查什么”，不能证明某篇论文满足条件，也不能让模型无引用地产生领域事实。

## 34. 术语表

| 术语 | 含义 |
| --- | --- |
| Claim | 论文或技术材料中的可审计主张 |
| Evidence | 带 source ID、locator 和来源哈希的支持材料 |
| Result | 论文报告值或本地复现实验值 |
| Reproduction | 在当前版本中主要指对已有实验结果的分析，不指自动执行代码 |
| Audit | 对主张、结果、设置、来源和不确定性的可追溯审查 |
| Transfer | 把方法迁移到新背景时的条件、风险和验证计划 |
| Repository audit | 对仓库声明的依赖、入口、命令、环境变量名称和缺口进行有界静态检查，不执行代码 |
| ISAC Profile | 实验性通感一体化物理层审查层；使用版本化注册表和引用降级，不改变通用评分 |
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
Latest code candidate note (2026-08-01): the final candidate wheel SHA-256 is `76A3F8C05D40031F81E97FB3538E8B595F7B6BD86CA9B1C3CC6657F3083A32F3`; it passed local build, distribution, installation, dependency, and module/console stdio gates. The final CodeBuddy MP4 is archived, but it does not prove a fresh full online Hy3 run for this exact wheel. The `3C940...` wheel completed the authorized paper, transfer, and ISAC workflows with 13 completed runs and 28 hash-verified artifacts. Visual Studio Code evidence `repository_8246ee4f34e0` belongs to the earlier `61F776...` build.
