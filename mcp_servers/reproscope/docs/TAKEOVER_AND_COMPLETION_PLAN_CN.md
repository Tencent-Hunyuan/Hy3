# Hy3 ReproScope 接管与完善计划

> 接管日期：2026-07-31（Asia/Shanghai）
> 接管人：Codex
> 当前分支：`feat/hy3-reproscope-mcp`
> 官方 Issue：[`Tencent-Hunyuan/Hy3#3`](https://github.com/Tencent-Hunyuan/Hy3/issues/3)
> 官方 PR：[`Tencent-Hunyuan/Hy3#187`](https://github.com/Tencent-Hunyuan/Hy3/pull/187)
> 文档用途：记录接管基线、未完成事项、后续验收方案，以及从接管开始的实际工作。

## 1. 维护规则

1. 本文档是接管后的单一进度账本。每次实质工作都在“工作日志”追加时间、目标、变更文件、验证结果和遗留问题。
2. `CURRENT_PROJECT_PLAN_CN.md` 保留产品方法、历史决策和长期路线；本文档只维护当前交付状态，不重复伪造历史。
3. 未经用户明确授权，不提交、不推送、不改写既有 11 个提交、不修改远端 PR 状态或描述。
4. `.env`、API Key、虚拟环境、缓存、临时 artifact、客户端私有配置和 `.vscode/` 不进入提交。
5. 所有“通过”结论必须绑定具体版本、Schema、提交或构建产物。旧版本证据不能直接证明当前工作树。

## 2. 2026-07-31 接管基线

### 2.1 仓库与远端

| 项目 | 当前事实 |
| --- | --- |
| 官方目标分支 | `Tencent-Hunyuan/Hy3:rhinobird2026` |
| Fork 功能分支 | `Cetaceos/Hy3:feat/hy3-reproscope-mcp` |
| 本地/远端 HEAD | 基础 HEAD `88f67b5`；本轮修复仍在工作树；`origin` 为 `cd95d6e`；本地 ahead 8，尚未 push |
| 官方目标分支关系 | 需 push 后重新核对；本轮不把未发布提交写成远端事实 |
| 官方 PR | #187，Open、非 Draft、base 正确、mergeable/clean |
| PR 公开规模 | 11 commits、67 files、+13,623/-0 |
| 官方检查 | 仅 `GITHUB_OPENSOURCE_SCAN_PIPELINE@PULL_REQUEST` 成功；没有 ReproScope CI 远端运行记录 |
| 官方评审 | 暂无 review、issue comment 或 inline review comment |
| Issue 认领 | `Cetaceos` 已于 2026-07-08 回复“已认领本任务” |
| 活动报名 | 外部问卷状态无法从仓库或 GitHub 核验，需参与者自行确认 |

PR #187 当前公开描述仍是 0.5.0 时代的五工具论文复现工作流，并把技术迁移写为未来能力。本地工作树已经发展为十工具、双工作流、静态仓库审计和 ISAC Profile，因此远端 PR 叙事不能代表本地当前状态。

### 2.2 本地工作树

在新增本文档之前：

- 30 个已跟踪文件有修改，累计约 `+3503/-169`。
- 有 30 个项目文件未跟踪，主要是迁移流程、仓库审计、ISAC Profile、样例和测试。
- `.vscode/mcp.json` 另行未跟踪，属于私有客户端配置，不应提交。
- 包版本为 `0.14.0`，`models.py` 的 Schema 为 `1.21`，README 和项目计划仍写 Schema `1.20`。
- `CHANGELOG.md` 的最新版本是 0.14.0/Schema 1.20，但 Schema 1.21 的 ISAC 变更已经存在于源码中。
- ISAC 实现、注册表和测试已经存在，但项目计划仍将 Wireless PHY Profile 标为未来工作。

这是一组未形成发布边界的连续开发成果，不是可以直接推送的发布候选。

### 2.3 已验证基线（接管时历史快照）

接管时使用项目 `.venv` 复核得到：

| 验证 | 结果 |
| --- | --- |
| pytest | 165 项通过 |
| Ruff lint | 通过 |
| Ruff format check | 61 个 Python 文件通过 |
| 论文离线评测 | 2/2 cases、49/49 checks、CAR=1.0 |
| 迁移离线评测 | 2/2 cases、67/67 checks、CAR=1.0 |

这些结果证明当前源码的本地回归状态，不替代当前版本的 wheel 验证、真实 Hy3 调用、双 GUI 客户端验证或远端 CI。

## 3. 官方要求对照

以下要求来自 2026-07-31 读取的官方 Issue #3 当前正文。

| 官方要求 | 当前状态 | 尚缺内容 |
| --- | --- | --- |
| 基于 `rhinobird2026` 开发并向该分支提 PR | 已满足 | PR #187 base 正确；后续仍需避免误切 `main` |
| 使用 MCP Python SDK 或 TypeScript SDK并遵循协议 | 已满足 | 0.15.0 wheel 的模块入口和 console script 均已完成 `initialize` 与 `tools/list` |
| 至少 3 个命名、参数和说明清晰的 Tool | 超额满足 | 本地代码和文档已统一为 10 Tool；远端 PR 描述仍需更新 |
| Server 内部调用 Hy3 API 完成核心推理 | 基础满足 | 0.5.0 五工具有真实 TokenHub 证据；当前迁移和 ISAC 路径缺少同版本真实调用证据 |
| 本地 stdio 运行 | 已满足 | 隔离 wheel 的两个入口均发现相同 10 Tool，当前参数 Schema 已核对 |
| API Key 不得硬编码，必须由环境变量传入 | 已满足 | 发布前继续做 secret/截图检查 |
| 至少两个不同 MCP 客户端验证 | 部分满足 | CodeBuddy 为用户运行记录，VS Code 有旧五工具截图；需在最终版本重新保存两客户端证据 |
| CodeBuddy/WorkBuddy 项目级配置或 CLI 命令及可运行 demo | 基础满足 | `.mcp.json` 和 README 已同步十工具定位；当前版本 GUI 演示仍待完成 |
| 可一键安装，不要求发布 PyPI/npm | 本地满足 | 0.15.0/Schema 1.21 wheel/sdist 已全新构建，wheel 已在隔离环境安装且 `pip check` 通过 |
| 完整 README：安装、配置、示例 | 已满足本地文档门禁 | 中英文 README 已同步 Schema 1.21、十工具、ISAC 边界和当前限制；PR 描述仍待更新 |
| Demo 视频或 GIF 展示客户端实际调用 | 未满足 | `docs/assets/` 只有两张 VS Code PNG，没有 GIF/视频 |
| Issue 评论认领并完成活动报名 | 认领已确认 | 报名问卷是外部状态，需参与者确认 |

## 4. 当前未完成部分

### P0：Ready PR 阻塞项

范围冻结和 0.15.0/Schema 1.21 本地发布契约已经完成。当前仍有以下外部阻塞项：

1. **补齐同版本真实 Hy3 证据。** 现有在线证据只覆盖 0.5.0 论文链。最终候选至少要验证论文语义路径和迁移语义路径；若保留 ISAC，还要验证显式 Profile 激活及 unknown 降级。
2. **补齐同版本双客户端证据。** CodeBuddy 与 VS Code 都应发现最终十工具，并各完成至少一次真实调用；截图/录屏必须脱敏并记录客户端、Python、Server、Schema 和调用工件。
3. **制作 Demo GIF/视频。** 这是官方明确要求，当前完全缺失。应使用短、压缩、无密钥的端到端流程，避免提交大 MP4。
4. **获得当前项目 CI 证据。** 官方 PR 目前只有开源扫描成功，没有 `ReproScope CI` 的远端运行。最终推送后需确认 Python 3.11/3.12/3.13、测试、双离线评测和构建全部成功。
5. **更新 PR 公开叙事。** PR 描述仍写五工具和“迁移能力未来补充”，与拟提交代码冲突；在代码、证据和范围冻结后必须重写。

### P1：发布一致性与可审查性

1. `ACCEPTANCE.md`、`CLIENT_VALIDATION_CN.md` 已在保留 0.5.0 历史证据的同时加入 0.15.0 候选矩阵；当前双 GUI 证据仍待补。
2. 中英文 README 已同步 Schema 1.21、Generic 默认、ISAC 显式/保守自动激活、建议性输出和不参与通用评分边界。
3. ISAC 已有独立合成正例和证据不足 fixture、版本化注册表、引用降级与报告/图回归；真实 Hy3 校准和客户端证据仍待补。
4. 当前 0.6.0 到 0.14.0 及 Schema 1.21 的改动混在一个大工作树中，需要按可运行、可回退的依赖顺序形成提交，避免人为拆出不能通过测试的中间状态。
5. 0.15.0 已从仓库外的全新输出目录构建 wheel/sdist 并记录 SHA-256；历史 `.hy3-reproscope` 工件仍不得作为新版本证据。
6. `.mcp.json` 的 description 已与论文复现、迁移评估和静态仓库审计范围一致。
7. 推送前需检查 staged 文件，明确排除 `.vscode/`、`.env`、虚拟环境、缓存、历史运行工件和其他私有材料。

### P2：不阻塞本次官方 PR

- 更复杂的单位换算、嵌套设置和自定义设置别名。
- `EvidenceKind` 对全部字段的进一步贯穿。
- ISAC 真实领域案例集扩充和长期校准。
- OCR、通用搜索、数据库、Web UI、受控执行第三方代码。
- 自动判断论文真假、创新性、学术不端或无实测数据的迁移性能预测。

上述项目不应在当前 PR 收尾阶段继续扩展。

## 5. 完善方案与验收顺序

### 阶段 A：范围与发布契约

目标范围冻结为：五工具论文复现、四工具技术迁移、一个静态仓库审计，共十工具；不再新增 Tool、UI、外部数据源或代码执行。

ISAC 作为 `0.15.0` 的 opt-in/保守自动检测 Profile 收尾，但只能标为“实验性、建议性、不影响通用评分”。进入 PR 的条件是：文档、独立 fixture、unknown/错误注册项降级测试、版本哈希和至少一次真实 Hy3 激活验证全部完成；若任一条件无法满足，则不删除本地成果，但从本次 PR 提交集排除。

验收出口：版本确定为 0.15.0、Schema 1.21；所有公开文档对工具数、范围和限制只有一种口径。

### 阶段 B：实现与文档一致性

1. 清理版本、Schema 和 CHANGELOG 矛盾。
2. 更新中英文 README、ACCEPTANCE、客户端验证、当前计划、MCP 示例描述。
3. 为 ISAC 增加独立正例、模糊激活、证据不足和非法注册项案例；明确注册表版本及哈希。
4. 检查报告、artifact、manifest、提示词和 Tool 参数中的版本/Profile 字段一致性。
5. 不修改历史 0.4/0.5 证据内容，只标明它们的历史版本边界。

验收出口：文档断言都能由当前代码、测试或保留证据直接证明。

### 阶段 C：本地发布门禁

按顺序执行：

1. Ruff lint 与 format check。
2. 全量 pytest。
3. 论文和迁移离线评测，保留机器可读结果。
4. 构建全新 wheel/sdist。
5. 在全新隔离环境安装 wheel，执行 `pip check`。
6. 从模块入口和 console script 分别做 stdio initialize、`tools/list`、参数 Schema 检查。
7. 核对安装包版本、运行时版本、Schema、十工具和 Profile 注册表哈希。
8. 扫描构建物和 staged 内容，确认无密钥、私有路径和临时 artifact。

验收出口：所有门禁在同一候选版本上通过，失败项不以旧版本结果替代。

### 阶段 D：官方要求的真实验收材料

1. 使用最终 wheel 或与其完全一致的源码环境运行真实 Hy3 论文链和迁移链。
2. 在 CodeBuddy 与 VS Code 中重新验证十工具发现和实际调用。
3. 保存脱敏截图，记录环境、版本、调用、run ID、artifact 和 manifest。
4. 录制短 GIF：客户端连接 -> Tool 发现 -> 真实调用 -> 确定性结果 -> 本地 artifact。控制分辨率、帧率和文件大小。
5. 对截图和 GIF 做逐帧密钥、用户名、绝对私有路径和敏感论文内容检查。

验收出口：官方“两客户端”和“Demo GIF/视频”要求具有当前版本的持久化证据。

### 阶段 E：提交与 PR 收尾

1. 先按依赖关系规划提交，使每个提交至少保持导入和测试可用；不改写已有 11 个提交。
2. 建议提交层次：共享 Schema/确定性审计增强；迁移与仓库审计；ISAC Profile（满足阶段 A 条件时）；文档/验收/发布证据。
3. 提交前逐项审核 staged 文件；未经用户明确授权不 commit/push。
4. 获得授权后，在推送大范围更新前把 PR #187 调整为 Draft；推送后等待 ReproScope CI 全矩阵完成。
5. 根据最终代码重写 PR 描述，列出十工具、两条主链、静态审计、Hy3/Python 分工、确定性案例、双客户端、GIF、安全边界和已知限制。
6. 只有当前提交的远端 CI、双客户端、真实 Hy3、安装包和 GIF 全部通过后，才恢复 Ready for review。

## 6. 需要用户参与或授权的事项

- 确认犀牛鸟活动报名问卷已经提交；该状态无法通过 GitHub 核验。
- 允许使用当前私有 Hy3/TokenHub 配置做最终在线调用，并接受相应 API 消耗。
- 在需要时配合 CodeBuddy GUI 验证或提供可操作会话；自动化测试不能替代官方要求的第二 GUI 客户端。
- 明确授权后才能执行 commit、push、切换 PR Draft/Ready、修改 PR 描述或上传附件。

## 7. 工作日志

### 2026-07-31 12:44 +08:00 - 建立接管基线

目标：核实官方要求、当前 PR、工作树真实状态和交付缺口，建立后续持续记录。

已完成：

- 完成本地对话 `019f414f-5e71-7330-b30c-e3166e360bdf` 归档并接收项目上下文。
- 阅读项目自有源码、文档、测试、fixture、脚本、示例、CI、历史 artifact 和 Hy3 微调相关实现；依赖环境、缓存、构建目录和真实 `.env` 仅做边界清点。
- 使用 GitHub API 读取官方 Issue #3 当前正文，确认全部硬性要求和 2026-07-31 的 Open 状态。
- 核实 `Cetaceos` 的“已认领本任务”评论；外部报名问卷无法核验。
- 使用 GitHub API 核实 PR #187：Open、非 Draft、base=`rhinobird2026`、mergeable/clean、11 commits、67 files；当前只有官方开源扫描成功且无评审评论。
- 对比 PR 描述、当前本地代码、README、项目计划、验收记录和客户端证据，识别五工具/十工具、0.14.0/Schema 1.21、ISAC 当前/未来等关键不一致。
- 复核工作树边界：约 `+3503/-169` 的已跟踪修改、30 个项目未跟踪文件及需排除的 `.vscode/mcp.json`。
- 记录接管时已完成的本地验证：165 项测试、Ruff、论文 49/49 和迁移 67/67 离线检查全部通过。
- 新增本文档；未修改实现、未提交、未推送、未改变远端 PR。

遗留：从阶段 A 开始执行范围冻结和 0.15.0/Schema 1.21 一致性收尾。

### 2026-07-31 15:34 +08:00 - 完成 0.15.0 本地发布门禁（历史记录，后续提交已更新）

目标：按已冻结的十工具范围完成版本、ISAC 边界、文档、构建产物和隔离安装的一致性收尾，不触碰远端状态。

已完成：

- 冻结范围为五工具论文复现、四工具技术迁移和一个静态仓库审计；不新增 Tool、UI、搜索、数据库或代码执行。
- 确定发布契约为包版本 `0.15.0`、Artifact Schema `1.21`，并同步 `pyproject.toml`、包 fallback 版本、
  `CHANGELOG.md`、`.mcp.json`、中英文 README、验收文档、Demo 脚本和当前项目计划。
- 将 ISAC 保持为实验性建议 Profile：Generic 默认，支持显式 `isac_phy` 和保守 `auto`，所有专项 finding
  固定 `affects_score=false`；无当前论文引用的分类、指标、假设和强 finding 会删除或降为 unknown。
- 增加独立 ISAC 与雷达样例、正常/证据不足离线 fixture，以及注册表不可变性、单领域不误激活、自动激活、
  显式证据不足降级、未知/无引用输出清理、证据图和报告接入回归。
- 加固 Profile 注册表版本、集合结构、唯一 ID 校验，并防止调用方修改缓存 payload。
- 全量 pytest 166 项、Ruff lint、Ruff format 61 个 Python 文件、论文离线评测 49/49、迁移离线评测
  67/67 全部通过，两组 Correct Abstention Rate 均为 1.0。
- 从全新输出构建 `hy3_reproscope_mcp-0.15.0-py3-none-any.whl` 和
  `hy3_reproscope_mcp-0.15.0.tar.gz`。wheel SHA-256 为
  `D06F85DF5AC2F3B91DD074C569B46CFE3B3631499784CA922F973FB39846CF8E`，sdist SHA-256 为
  `F2E485BBD0FF09BA42E660C66AF61B54796DCFD1D6272382E0C8C6C7D286F779`。
- 在全新隔离环境安装 wheel；`pip check` 通过，运行时版本为 0.15.0、Schema 为 1.21，ISAC 的
  taxonomy/metrics/assumptions/risk-rules package data 均可读取，集合数量分别为 24/28/12。
- 从隔离 wheel 的模块入口和 console script 分别完成真实 MCP stdio `initialize` 与 `tools/list`，均发现
  相同 10 Tool；核对了 `domain_profile`、`profile_request_source`、`group_by/group_filters`、仓库审计参数和
  论文/迁移链的可选仓库工件参数。
- 审核 wheel 43 个文件和 sdist 102 个文件，未发现 `.vscode`、真实 `.env`、虚拟环境、运行工件、缓存或
  `.pyc`；四份 ISAC JSON 注册表均包含在 wheel 中。
- 使用安装后的 0.15.0 对项目自身执行只读静态审计：65 个文件、9 个依赖、6 个入口、16 个环境变量名称、
  2 个缺口、0 warning，扫描未截断且未执行仓库代码。两个缺口是未提供 lockfile 和依赖未完全精确锁定。
- 更新 `CURRENT_PROJECT_PLAN_CN.md` 和本文档中的候选版验证结果；保留 0.4/0.5 在线与 GUI 记录为历史快照。
- 未调用付费 API，未操作 GUI，未提交、未推送、未修改 PR、未上传附件；`.vscode/` 继续排除在交付范围外。

遗留：

- 0.15.0 真实 Hy3 论文链、迁移链和 ISAC 显式/自动激活验证。
- CodeBuddy 与 Visual Studio Code 的当前十工具发现、实际调用和脱敏持久证据。
- Demo GIF/视频、远端 ReproScope CI、最终 staged 文件复核和 PR 描述同步。
- commit、push、PR Draft/Ready、PR 描述和附件操作继续等待用户明确授权。

### 2026-07-31 - P2 ISAC 校准基础设施

本轮在已推送的 P0/P1 发布门禁之后，继续按 P0→P3 路线落地可在本地可靠验证的 P2 部分；没有把真实论文、专家标注或客户端验证写成已完成。

已完成：

- 新增 `profiles/isac_phy/calibration.py`，定义严格的 Evidence Card、case split（development/calibration/held_out/negative/demo）和预测记录模型；
- 新增描述性校准指标：激活 TP/FP/TN/FN、precision/recall/F1、false activation rate、风险规则集合 precision/recall/F1、correct abstention rate 和 inter-run stability；分母为零保留 `null`；
- 新增 `prediction_from_claims_result` 适配器，区分 Evidence Card `case_id` 与 Tool `run_id`，只读取已经过 Profile 归一化的 risk finding；
- 新增合成 fixture、case Schema、离线脚本 `scripts/run_isac_calibration.py`、回归测试和 `docs/ISAC_CALIBRATION_CN.md`；README/CHANGELOG 已明确“描述性、合成、非 benchmark”边界；
- 通过完整 pytest、Ruff lint/format、0.15.0 wheel/sdist 构建及 distribution 内容检查。
- CI 增加独立的 `Run ISAC calibration fixture` 步骤，避免只验证库函数而遗漏脚本入口。

仍未完成：

- 领域专家标注、真实论文正负样本、held-out 校准、引用准确率标注和风险规则阈值选择；
- 0.15.0 真实 Hy3 论文/迁移/ISAC 调用、CodeBuddy/VS Code 当前十工具证据、Demo GIF、远端 CI 和 PR 正文同步。

本地临时 pytest 目录由本轮创建后已删除；本接管文档继续保持未跟踪，不进入项目提交。

本轮已创建本地提交 `5d5a39a` 和 `b1f9212`；三次 `git push` 均在访问 GitHub 443 时失败（连接重置/无法连接），因此远端当前仍停留在 `cd95d6e`，本地分支 ahead 2。未改变提交历史，待网络恢复后执行 `git push origin feat/hy3-reproscope-mcp`。

### 2026-07-31 - P2/P3 代码侧收尾（历史记录，未 push）

目标：在不新增 Tool、不执行第三方代码、不改变 0.15.0 Artifact Schema 的前提下，完成当前可安全落地的 P2/P3 工程增强；按用户最新要求暂不 push。

已完成：

- MCP 增加只读 metadata、ISAC registry、run summary 和 validated manifest Resources；metadata 明确本地 artifact 写入与“禁止代码执行”的真实策略。
- `RunRecoverySnapshot` 记录 Schema、可复用 artifact、恢复起点和安全错误码；`Workspace.inspect_run` 对 completed/running/failed 状态给出确定性恢复建议，永不自动恢复执行。
- ISAC calibration 增加引用、unsupported assertion 和 UAR/CAR 指标，fixture 必须声明 profile version；Claims 适配器对重复 finding/citation 做稳定去重。
- metric registry 增加 latency、throughput、spectral efficiency 的显式兼容单位换算；未知单位、缺失一侧单位和 dB 仍不自动转换。
- 补齐 Resource、manifest、恢复分支、校准去重、单位换算和版本边界回归测试，并同步 README 与校准边界说明。

验证：项目虚拟环境下 `pytest` 通过（当前 185 项）、Ruff lint/format 通过；论文离线 49/49、迁移离线 67/67、ISAC calibration fixture、0.15.0 build、distribution check、`pip check` 和模块/console stdio smoke 均通过。

仍未完成：真实 Hy3/专家 calibration/held-out、双客户端当前版本证据、Demo GIF、远端 CI 和 PR 正文；P3 受控第三方代码执行继续明确延期，不进入本轮。

### 2026-07-31 - 单位后缀对称性补强与最终本地复核（历史记录）

本轮继续只处理代码侧的低风险 P2 边界：论文指标名中的显式单位后缀（例如 `latency_ms`、`throughput_mbps` 和
`spectral_efficiency_mbps_hz`）现在与结果列名采用同一安全换算路径，避免只有一侧使用 `unit` 字段时产生不一致。
新增 throughput/spectral-efficiency 跨单位回归用例；未知单位、缺失一侧单位、线性/dB 变换和自定义指标仍保持拒绝自动换算。

最终本地复核：185 项 pytest、Ruff lint/format、论文 49/49、迁移 67/67、ISAC calibration fixture、模块与
console stdio 各发现 10 个 Tool、`pip check`、`build --no-isolation` 以及 distribution check 均通过。隔离构建
仍受本机临时环境安装网络/编码错误影响，但非隔离构建产物和内容门禁已通过。

### 2026-07-31 - 单侧单位与校准版本门禁修复

本轮针对审查发现继续收紧代码和交付证据：

- metric-specific linear units 在一侧缺失或显式单位不在注册表时返回 `unresolved_metric_unit`，保留统计均值但不计算
  delta、relative delta 或 severity；新增 latency 单侧/未知单位、注册表边界和单位契约回归测试。
- `load_calibration_cases` 默认校验 fixture `profile_version` 必须等于当前安装的 `ISAC_PROFILE_VERSION`；错误版本在库 API
  层直接拒绝，而不是只依赖脚本入口。
- 验收清单加入完整迁移四工具链和静态仓库审计的客户端最小调用矩阵；主计划同步 Resources、恢复建议、描述性 UAR/CAR
  harness 和真实校准的未完成边界。
- 当前验证为 190 项 pytest、Ruff lint/format、论文 49/49、迁移 67/67、ISAC calibration fixture、
  `build --no-isolation`、distribution check、当前 wheel 的 `.verify-venv` 安装、`pip check`，以及模块/console stdio
  各发现 10 个 Tool。
- 当前 0.15.0 wheel SHA-256 为 `2FBCECF123BEC5D8AE93F7715F1C81901C91C6BA863126170E4CA4855F1090C4`；
  sdist SHA-256 由 `scripts/check_distribution.py` 在构建后输出，不写入会随 sdist 分发的文档，避免自引用。
  普通隔离构建仍需外部网络/编码环境正常后复核。

仍未完成：真实 Hy3/专家 calibration/held-out、双客户端当前版本证据、Demo GIF、远端 CI 和 PR 正文；P3 受控第三方代码执行继续延期。

### 2026-07-31 - 分发证据自引用边界与最终本地复核

本轮继续收紧交付边界，处理 sdist 中的本地接管文档泄漏和自身哈希过期问题：

- `pyproject.toml` 明确将本接管账本排除在公开 sdist 外；发布证据矩阵和当前项目计划仍保留在 sdist 中。
- `scripts/check_distribution.py` 现在同时门禁公开证据文档、接管账本泄漏、包内 ISAC 数据和本地环境文件，并输出每份归档的 SHA-256。
- 源码计划不再嵌入 sdist 自身哈希；构建后哈希以门禁脚本输出为准，避免文档参与归档后产生必然过期记录。
- 重建 `0.15.0` wheel/sdist；当前 wheel 哈希为 `2FBCECF123BEC5D8AE93F7715F1C81901C91C6BA863126170E4CA4855F1090C4`，sdist 哈希由脚本输出。
- 最终复核通过 190 项 pytest、Ruff lint/format、论文 49/49、迁移 67/67、ISAC calibration、模块/console stdio、
  `build --no-isolation` 和 distribution 内容门禁；普通隔离构建仍受本机临时环境网络/编码条件影响。

仍未完成：真实 Hy3/专家 calibration/held-out、双客户端当前版本证据、Demo GIF、远端 CI 和 PR 正文；这些外部验收不在本轮本地代码修改范围内。

### 2026-07-31 - 接管后的 0.15.0 实时证据固化

本轮接管后继续处理用户指定的真实验证和科研校准边界，未把网络失败或截图发现证据写成完整验收：

- 核对并记录 0.15.0 wheel 的真实论文五工具链：`claims_72d584371d93`、`compare_162fab0953f1`、
  `score_006a58fdde8d`、`graph_e877d6d38a8b`、`report_c4755f313d94`；五个 manifest 均为 completed，
  Schema 1.21，content/payload hash、父 artifact 和确定性指标已写入 `docs/LIVE_VALIDATION_0_15_CN.md`。
- 新增 `scripts/run_live_transfer_validation.py` 和 `scripts/run_live_isac_validation.py`，二者都要求显式
  `REPROSCOPE_RUN_LIVE=1`，并输出版本、run ID、artifact hash、manifest 状态和安全边界；迁移/ISAC 当前因端点连接失败未形成真实结果。
- 将用户提供的 CodeBuddy/Visual Studio Code 十工具发现截图复制到 `docs/assets/`，更新客户端和发布证据矩阵；
  另生成截图证据 montage GIF，并明确它不是完整交互录屏。
- 通过 Crossref 公开元数据整理 `evals/isac_public_candidate_cases.json`，包含 3 个 ISAC/雷达通信正例候选和
  2 个雷达单领域负例候选；它们明确标为 `public_candidate`，尚未作为专家标注、真实 Calibration 或 Held-out ground truth。
- 更新验收、发布证据、校准边界和当前计划；新增 `requirements.lock` 并让静态审计识别该 lockfile，保留长期债务：下载哈希、复杂 YAML/日志/嵌套配置、分组组合上限、
  prompt injection 非绝对防护、静态仓库审计不执行安装/第三方代码，以及远端 CI/PR 描述仍待收尾。
- 用重建后的 0.15.0 wheel 对仓库再次做只读静态审计：72 files、58 dependencies、10 entrypoints、16 env names、
  `has_lockfile=true`、0 gaps、0 warnings、未截断；依赖 metadata 的 pinned ratio 为 0.8448，lockfile 提供精确解析版本。
- 当前重建 wheel SHA-256 为 `07FE0F3A9165C3FBD793CAC560DC29F32065185EBA4ABB4BCDA2D5E566D9FFD2`，sdist SHA-256 为
  `CC238301C542695A9FF7CC1FE3AB638F3CC4619A074F54556A2E800A1184028F`；`requirements.lock` SHA-256 为
  `2C4F4B31A223B8C794677ACACEDBB12DE04C41D55E6D47CB39FFB2CF70D63EAB`。

本轮未提交、未 push、未修改 PR #187；下一步优先级是端点可达后执行迁移和 ISAC 脚本、在两端完成当前 wheel 的一次真实 Tool 调用，
再按 staged 文件复核、分批 commit、同步 PR 描述并等待远端 CI。

### 2026-07-31 - 0.15.0 迁移与 ISAC 真实链补齐

本轮在受控外网权限下使用 `.verify-venv` 安装的 `hy3-reproscope-mcp 0.15.0` 完成了此前缺失的直接 Hy3 证据：

- 技术迁移五步链全部 `completed`：`solution_a81e611a4b05`、`repository_9e4751e07605`、
  `transfer_dbc4869a1d28`、`transfer_graph_c9de65645280`、`transfer_report_22d597819a81`。结果为
  `overall_score=32.75`、`high_risk`、`graph_validated=true`，未提供目标性能点预测或法律结论；全部 artifact 的
  content/payload hash 已写入 `docs/LIVE_VALIDATION_0_15_CN.md`。
- ISAC 三案例全部 `completed`：显式 `claims_581f677108fc`、自动正例 `claims_d3da5239dbe2`、自动雷达负例
  `claims_ca4ade340ba4`。显式与自动正例 effective profile 为 `isac_phy`，雷达负例保持 `generic`；三份
  artifact 与 run manifest hash、confidence、finding 数和风险数已写入同一证据文档。
- 第一次 ISAC 尝试出现默认输出预算下的自动正例 JSON 截断，第二次以 `HY3_MAX_TOKENS=32000`、
  `HY3_REASONING_EFFORT=low` 完成调用；随后修复 `run_live_isac_validation.py` 对不存在的 `activation.reason` 字段
  的读取，并加入回归测试。该修复只影响证据摘要，不改变 0.15.0 核心 Tool Schema。
- 在上述文档更新后重新构建并通过 distribution check：最终 wheel SHA-256 为
  `B97948E8A0E81985BC35A2F17708721A75EA480FB57E0C0E7153498DFC19473E`，最终 sdist SHA-256 为
  `62F9C12C109872ADBA2862A974D94CFDE09D30997DCE5B467A4C57A4E6EE9A32`；sdist 自哈希不写入公开文档，避免自引用。
- 保持边界：上述输入仍是仓库合成示例，真实 Hy3 调用不等于领域质量 benchmark；ISAC finding 继续固定
  `affects_score=false`。专家标注、真实 Calibration/Held-out、引用准确率与风险阈值选择仍未完成。

本轮仍未完成：CodeBuddy/Visual Studio Code 各一次当前 wheel 的真实 Tool 调用、远端 ReproScope CI、PR #187
正文同步和 push；本机没有 GitHub 写权限，不能伪造这些外部状态。长期技术债务继续保留：下载哈希锁定、复杂 YAML/日志/嵌套配置、分组组合上限、prompt injection 非绝对防护，以及不执行第三方代码的静态仓库审计边界。

本轮已分批创建本地提交：`620387d`（live validators）、`1aef518`（实时证据与文档）、`332ab86`（lockfile/CI 门禁）、
`c410ea0`（客户端验收提示）。当前分支相对 `origin/feat/hy3-reproscope-mcp` ahead 4；在 PR 正文可同步且凭据可用前保持未 push。

### 2026-08-01 - P2/P3 代码侧增强复核与当前候选重建

本轮接管后继续处理本地可安全落地的部分，保持未 commit、未 push：

- ISAC 校准接口增加逐风险规则指标、引用 exact-set accuracy、显式 UAR/CAR、calibration-only 阈值选择、held-out 冻结应用、分组/content hash 防泄漏，以及严格的双标注者/仲裁/脱敏/冻结 split 导入门禁；空模板仍明确不是专家真值。
- YAML 使用 alias-free safe loader，并限制嵌套深度、节点数和多文档摘要；LOG 保留原文行定位并产生有界 key/value 结构摘要；嵌套配置可进入确定性设置核对。
- Prompt injection 增加 NFKC/零宽字符归一化、warning/quoted-data 边界和 `REPROSCOPE_PROMPT_INJECTION_POLICY=reject` fail-closed 入口；仍明确 best-effort，未宣称绝对防护。
- 静态仓库审计增加下载 hash 覆盖率/完整性指标和 `DOWNLOAD_HASHES_NOT_LOCKED` 缺口；MCP Tool 第三方执行保持 default-deny，仅记录命令 SHA-256。独立受控执行 API 要求显式 opt-in、Python 脚本白名单和外部 `bubblewrap`/`sandbox-exec`，Windows 或无沙箱环境 fail-closed。
- 迁移报告继续要求顶层 `graph_validated=true`，并在响应、manifest 和 Markdown 同步暴露；校准 Schema 的 `content_hash` 约束与运行时小写 SHA-256 校验保持一致。
- 重新验证：全量 pytest 267 项通过；Ruff check/format 通过；`git diff --check` 通过；论文离线 49/49、迁移离线 67/67；当前 0.15.0 wheel/sdist 构建、归档内容检查、隔离 wheel 安装、`pip check` 和模块/console stdio 双入口 10 Tool 发现均通过。
- 当前代码侧候选 wheel SHA-256 为 `61F776DD297EFEDBB52B5D1CEB6A13CA917626E6BB6B30AB052CFA53E8524641`；sdist 哈希由 `scripts/check_distribution.py` 输出但不回写 sdist 内文档。该最终 wheel 已完成实时 Hy3 三链；此前 `07FE...` wheel 只保留为历史证据。
- `requirements.lock` 已重生成完整的 `--require-hashes` 集合（663 个 SHA-256，覆盖通用、源码和平台分发），当前文件 SHA-256 为 `A9BCEC436179BDDED5CC035629FD84C624927583E4CCF708796A650948924471`；CI 安装命令使用 `--require-hashes` 并覆盖 Linux、Windows、macOS。

Visual Studio Code 1.131.0 已通过最终 wheel 完成静态仓库审计 Tool 调用：`repository_8246ee4f34e0`、Schema 1.21、0 gaps、0 warnings、未截断、`executed_repository_code=false`；artifact content/payload hash 为 `8f271a...`/`34342b...`，脱敏索引通过 `validate_client_evidence.py`。扫描器同时修复了本地 `.test-tmp`/验证环境污染审计范围的问题。

最终发布归档：wheel SHA-256 `61F776DD297EFEDBB52B5D1CEB6A13CA917626E6BB6B30AB052CFA53E8524641`；固化最终 wheel 在线三链证据后的 sdist SHA-256 为 `3A41AF457AB01D1089DB759B58AFB63C44A82EF4CAD731D298FF67E54796C5D4`。sdist 包含机器可校验的 VS Code 与在线状态索引并排除本接管账本，避免自引用；wheel preflight 返回 `ready_for_live`。

核心代码与证据提交已推送；隔离在线启动修复提交 `3e1f219` 对应 ReproScope CI run `30686681999` 的 Linux 3.11/3.12/3.13、Windows 3.11 和 macOS 3.11 五任务全部成功，live-validation 按设计跳过。PR #187 正文同步 0.15.0 十工具与当前证据/限制。

用户明确延期的事项：两名真实 ISAC 专家标注、真实 Calibration/Held-out UAR/CAR 与阈值结果，以及完整 Demo GIF。最终 wheel 的仓库合成样例外发已获授权；首次真实请求暴露 `-I` 下共享安全模块不可导入，现已用固定脚本白名单 bootstrap 修复，并增加白名单、路径逃逸和真实隔离子进程回归。配额恢复后最终 wheel 已完成论文、迁移和 ISAC 三链：13 个 run 均 completed，28 个 artifact 的适用哈希均独立匹配，脱敏汇总 SHA-256 为 `4848C29EDEBBD34666825909155924744C71995EDF78CDE22592B8382E88D628`。Prompt Injection 保持 best-effort/fail-closed 分层，不能作“绝对防护”承诺；受控第三方执行已提供外部 OS 沙箱强制的独立有界 API，但不暴露为 MCP 通用代码执行 Tool。
