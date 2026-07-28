# 犀牛鸟 Hy3 MCP 参与项目调研

## 1. 调研时间与范围

- 调研日期：2026-07-23
- 仓库：<https://github.com/Tencent-Hunyuan/Hy3>
- 目标 Issue：<https://github.com/Tencent-Hunyuan/Hy3/issues/3>
- 正确目标分支：`rhinobird2026`
- 检索范围：公开 PR 标题、PR 描述、目标分支、状态、改动文件、README、MCP Server
  入口和 Hy3 Client

筛选标准：

1. PR 的 base 必须是 `rhinobird2026`；
2. PR 明确实现 Hy3 MCP Server，而不是只写快速入门、普通 Web 应用或 Issue #4 展示项目；
3. PR 在检索日仍公开可访问；
4. 同一作者的重复 PR 分别计入 PR 数，但作者只计一次。

本报告不是代码安全审计，也不替其他项目复现其全部声明。PR 描述中的测试、客户端和在线
调用结果均标记为“作者声明”；只有目录、README 和代码结构是本轮直接核对的公开证据。

## 2. PR 与作者数量核验

用户给出的数量为 7，但 2026-07-23 的公开检索结果已经明显增加。

| 项目 | 数量 |
| --- | ---: |
| 标题或描述命中 MCP 的候选 PR | 34 |
| base 错误指向 `main` | 2：#7、#26 |
| 文档/普通应用而非 Issue #3 MCP Server | 4：#8、#34、#37、#62 |
| 符合本报告筛选条件的 PR | 28 |
| 不同作者 | 27 |
| Draft | 1：#118 |
| 同一作者的明显重复提交 | #121、#122，作者均为 `262352` |

因此，“当前已有 7 位参与者”已经不是有效快照。本报告以当前可验证的 **28 个 PR、27
位作者**为准。这个数字来自关键词和逐项 base/内容核验；后续若有新 PR，数量仍会变化。

## 3. 项目总览

| PR | 作者 | 场景 | 状态 | 说明 |
| --- | --- | --- | --- | --- |
| [#5](https://github.com/Tencent-Hunyuan/Hy3/pull/5) | xyaohubery | 通用对话、代码与分析 | Open | MCP Server 与 quickstart 合并提交 |
| [#10](https://github.com/Tencent-Hunyuan/Hy3/pull/10) | kimariyb | 代码评审 | Open | pip 包、3 Tool、客户端文档和演示 |
| [#14](https://github.com/Tencent-Hunyuan/Hy3/pull/14) | Sealessland | 深度研究 | Open | 搜索、网页读取、Hy3 综合 |
| [#23](https://github.com/Tencent-Hunyuan/Hy3/pull/23) | Ricky-7-Yan | 通用多场景 | Open | 代码评审、文档问答、数据洞察、计划 |
| [#30](https://github.com/Tencent-Hunyuan/Hy3/pull/30) | BoyuChen1224 | 通用开发助手 | Open | 健康检查、评审、仓库问答、长文总结 |
| [#39](https://github.com/Tencent-Hunyuan/Hy3/pull/39) | Acture | 安全审计 | Open | 命令、diff、密钥和漏洞情报 |
| [#45](https://github.com/Tencent-Hunyuan/Hy3/pull/45) | dredgeship | 知识库问答 | Open | TokenHub、本地文件解析与检索 |
| [#53](https://github.com/Tencent-Hunyuan/Hy3/pull/53) | xy200303 | 数据分析 | Open | 大型数据分析实现 |
| [#55](https://github.com/Tencent-Hunyuan/Hy3/pull/55) | zzstar101 | 本地知识库 | Open | 文件索引与问答 |
| [#57](https://github.com/Tencent-Hunyuan/Hy3/pull/57) | mkun-dev | 代码评审 | Open | 双语文档、多客户端配置和 GIF |
| [#64](https://github.com/Tencent-Hunyuan/Hy3/pull/64) | shsaihdsaiudh | CI 故障分析 | Open | 日志诊断、运行对比、工作流审查、修复计划 |
| [#71](https://github.com/Tencent-Hunyuan/Hy3/pull/71) | jbykkk | 代码评审 | Open | diff 读取与 Hy3 审阅 |
| [#74](https://github.com/Tencent-Hunyuan/Hy3/pull/74) | lazypool | 通用 MCP | Open | 3 Tool 基础实现 |
| [#79](https://github.com/Tencent-Hunyuan/Hy3/pull/79) | LiaoHaoXing123 | CSV 数据分析 | Open | 本地聚合、Hy3 分析、Vega-Lite 图表 |
| [#96](https://github.com/Tencent-Hunyuan/Hy3/pull/96) | wxj006007 | 技术方案评审 | Open | 面向技术提案的审阅流程 |
| [#100](https://github.com/Tencent-Hunyuan/Hy3/pull/100) | EricChan2028 | 通用助手 | Open | 即插即用 MCP Server |
| [#102](https://github.com/Tencent-Hunyuan/Hy3/pull/102) | huayou712-maker | 代码助手 | Open | 面向代码任务的多 Tool |
| [#104](https://github.com/Tencent-Hunyuan/Hy3/pull/104) | luohuixi | 代码审核 | Open | 混元模型代码评审 |
| [#105](https://github.com/Tencent-Hunyuan/Hy3/pull/105) | cai-56 | TaskRelay | Open | 任务转交与协作场景 |
| [#106](https://github.com/Tencent-Hunyuan/Hy3/pull/106) | xianggkl | 深度研究 | Open | 搜索和研究工作流 |
| [#109](https://github.com/Tencent-Hunyuan/Hy3/pull/109) | zhang66633 | 反模式设计审查 | Open | 从反例角度审阅设计方案 |
| [#118](https://github.com/Tencent-Hunyuan/Hy3/pull/118) | Kanghz87 | OpenAPI 治理 | Draft | 静态审计、兼容性差异、契约测试 |
| [#121](https://github.com/Tencent-Hunyuan/Hy3/pull/121) | 262352 | 数据分析 | Open | 4 Tool 数据分析与问答 |
| [#122](https://github.com/Tencent-Hunyuan/Hy3/pull/122) | 262352 | 数据分析 | Open | 与 #121 高度重合的后续 PR |
| [#130](https://github.com/Tencent-Hunyuan/Hy3/pull/130) | Even1115 | MCP 质量门禁 | Open | TypeScript；当前仍在开发 |
| [#133](https://github.com/Tencent-Hunyuan/Hy3/pull/133) | ilovecplusplus230 | 数据分析 | Open | 数据加载、搜索、分析和图表建议 |
| [#134](https://github.com/Tencent-Hunyuan/Hy3/pull/134) | dujunjin | 数据分析 | Open | 3 Tool、小而完整、双语文档 |
| [#139](https://github.com/Tencent-Hunyuan/Hy3/pull/139) | Hanlin-YE | B2B Lead Intelligence | Open | 垂直业务研究与线索评分 |

## 4. 代表项目技术分析

### 4.1 PR #14：Deep Research

公开证据：

- README：`mcp_servers/deep_research/README.md`
- Server：`mcp_servers/deep_research/src/hy3_research_mcp/server.py`
- Hy3 Client：`mcp_servers/deep_research/src/hy3_research_mcp/hy3_client.py`
- stdio smoke：`mcp_servers/deep_research/scripts/stdio_smoke.py`

实现使用 MCP Python SDK、FastMCP 和 stdio，注册 5 个 Tool。DuckDuckGo 搜索和网页读取由
本地代码完成，Hy3 负责研究综合。README 从用户工作流切入，Tool、安装、客户端、测试和
安全边界分区清晰。

作者明确说明真实 Hy3 endpoint 未在 CI 中验证，只验证了真实 stdio 和实时网页来源。这种
证据边界写法值得学习。需要注意，其 Hy3 Client 将 `reasoning_effort` 放在
`chat_template_kwargs`，更适合自部署接口；腾讯云 TokenHub 是否兼容需要额外核对。

### 4.2 PR #39：Security Audit

公开证据：

- README：`mcp_servers/security_audit/README.md`
- Server：`mcp_servers/security_audit/src/hy3_security_mcp/server.py`
- Hy3 Client：`mcp_servers/security_audit/src/hy3_security_mcp/hy3_client.py`
- 评测：`mcp_servers/security_audit/eval/`
- 测试：`mcp_servers/security_audit/tests/`

项目把确定性命令规则、密钥扫描、OSV 数据和 Hy3 安全审阅结合起来，并建立了带正负样本的
评测集。作者在 README 中报告漏检类别，而不是只给总分，这是最有价值的部分。

不足是提交规模很大：92 个文件、约 1.1 万新增行，双语内容并排书写也使 README 较重。
ReproScope 可以借鉴“诚实分母、保留失败案例”的评测方法，不应照搬其规模。

### 4.3 PR #45：Knowledge Base QA

公开证据：

- `src/hy3_mcp/server.py`
- `src/hy3_mcp/hy3_client.py`
- `src/hy3_mcp/knowledge_base.py`
- 根目录 `README.md`、`pyproject.toml` 和 `demo3.mp4`

优点是场景简单，TokenHub 调用链短，容易演示。主要问题是包没有放在独立
`mcp_servers/<name>/` 目录内，并直接修改仓库根目录 README、LICENSE 和 pyproject；同时提交
MP4。对多人活动分支而言，这会提高冲突和审查成本，不适合 ReproScope 仿照。

### 4.4 PR #57：Code Review

公开证据：

- 中文 README：`mcp_servers/code_review/README_CN.md`
- Server：`mcp_servers/code_review/src/hy3_code_review/server.py`
- 客户端配置：`mcp_servers/code_review/examples/clients/`
- GIF：`mcp_servers/code_review/docs/demos/`

README 先列用户能做的三件事，再进入安装和客户端配置，理解成本较低。项目提供双语 README
和多个客户端示例。

不足是“插入客户端即可获得”等中文不自然，295B 参数对使用说明价值有限；该 PR 还同时修改
`quickstart/`，超出单一 MCP 包的最小范围。ReproScope 应保留独立目录和功能导向的开场。

### 4.5 PR #64：CI Copilot

公开证据：

- 中文 README：`mcp_servers/hy3_ci_copilot/README_CN.md`
- Server：`mcp_servers/hy3_ci_copilot/src/hy3_ci_copilot/server.py`
- Hy3 Client：`mcp_servers/hy3_ci_copilot/src/hy3_ci_copilot/hy3_client.py`
- 客户端记录：`mcp_servers/hy3_ci_copilot/docs/client-validation.md`
- stdio smoke：`mcp_servers/hy3_ci_copilot/scripts/stdio_smoke.py`

这是中文表达和交付结构较好的项目。开头两句话直接说明输入、Hy3 输出和不执行模型建议的
边界；客户端验证写明版本、命令和超时限制。Hy3 Client 还包含错误脱敏、超时和不同 Provider
请求形状。

可借鉴点是把“客户端配置”和“客户端实测记录”分开，并把数据会发送到远端 endpoint 的事实
放在 README 前部。ReproScope 的 `LIVE_VALIDATION_0_5_CN.md` 采用同样的证据分层。

### 4.6 PR #79：CSV Data Analysis

公开证据：

- README：`hy3_mcp_server/README.md`
- Server：`hy3_mcp_server/src/hy3_mcp_server/server.py`
- 数据读取：`hy3_mcp_server/src/hy3_mcp_server/data_loader.py`
- 客户端视频：`hy3_mcp_server/Cline演示工具使用.mp4`、`WorkBuddy演示工具使用.mp4`

README 的“核心能力”列表具体，四步工作流也容易演示。它将本地精确聚合与 Hy3 解释分开，
和 ReproScope 的确定性统计思路一致。

不足是两个 MP4 使 PR 新增量超过 3 万行等价体量，目录也没有采用活动中逐渐形成的
`mcp_servers/<name>/` 约定。ReproScope 应使用压缩 GIF、PR attachment 或外部视频链接，
避免把大视频塞进首次 push。

### 4.7 PR #118：API Guardian

公开证据：

- 中文 README：`mcp_servers/api_guardian/README.md`
- Server：`mcp_servers/api_guardian/src/hy3_api_guardian/server.py`
- Hy3 Client：`mcp_servers/api_guardian/src/hy3_api_guardian/hy3_client.py`
- 在线记录：`mcp_servers/api_guardian/docs/verification/`
- Demo：`mcp_servers/api_guardian/docs/verification/assets/cursor-native-mcp-demo.gif`

这是当前最接近完整交付标准的样本。项目先做 OpenAPI 确定性解析、静态检查和兼容性比较，
再让 Hy3 解释影响；同时限制路径、文件大小、嵌套、YAML alias、`$ref` 深度和模型上下文，
并在发送前脱敏凭据。作者声明已用真实 TokenHub 调用三个 Tool，并在 CodeBuddy 和 Cursor
完成验证。

README 的优点是首屏说明“做什么、怎么做、为什么可信”，随后才给架构、安装和配置。它也
诚实写明确定性差异引擎不是完整形式化证明。ReproScope 最值得学习的是这种具体限制表达，
而不是复制 OpenAPI 领域能力。

### 4.8 PR #130：MCP Quality Gate

公开证据：

- README：`mcp_servers/mcp_quality_gate/README.md`
- Server：`mcp_servers/mcp_quality_gate/src/server.ts`
- 协议检查器：`mcp_servers/mcp_quality_gate/src/inspector/`
- 测试：`mcp_servers/mcp_quality_gate/tests/`

这是少数 TypeScript MCP SDK 项目。它对被检查 Server 做进程隔离、超时、输出上限、stdout
污染检测和环境变量白名单，工程设计有真实技术含量。

README 明确标注 Work in progress，且没有把尚未完成的 Tool 伪装成可用功能；但 PR 元数据
并非 Draft，PR 描述也承认三个 Tool 仍返回“未实现”。这种“文档诚实、提交状态不一致”的
情况不应照搬。ReproScope 当前所有公开 Tool 都应保持可调用，不新增占位 Tool。

### 4.9 PR #134：Data Analyst

公开证据：

- 中文 README：`mcp-servers/hy3-data-analyst/README_CN.md`
- Server：`mcp-servers/hy3-data-analyst/src/hy3_data_analyst/server.py`
- Hy3 Client：`mcp-servers/hy3-data-analyst/src/hy3_data_analyst/hy3.py`
- 验证：`mcp-servers/hy3-data-analyst/VALIDATION.md`

项目只保留 3 个 Tool，README 很短，开头直接说明支持的文件、处理流程和客户端。它把
“自动测试通过”和“真实远端模型不可用”分开，且单独列出已知限制。这是适合首次 PR 的
克制写法。

不足是 Hy3 Client 使用自部署式 `chat_template_kwargs`，真实 TokenHub 路径没有验证。
ReproScope 已有 Provider-aware 请求形状和真实 TokenHub E2E，可将其作为相对优势说明。

## 5. 常见技术路线

| 路线 | 常见做法 | 对 ReproScope 的判断 |
| --- | --- | --- |
| MCP Python SDK + FastMCP | 最常见，stdio 启动，装饰器注册 Tool | 已采用，继续保持 |
| TypeScript SDK | 少数项目用于进程和协议工具 | 当前没有迁移必要 |
| OpenAI-compatible Hy3 Client | `openai` 或 `httpx` | 已采用；Provider-aware 处理更完整 |
| 本地确定性处理 + Hy3 解释 | 静态规则、统计、diff 后送 Hy3 | 高度适合，属于核心差异 |
| 路径根目录约束 | `allowed_root` + real path | 已采用 |
| 结构化模型 | Pydantic / JSON Schema | 已采用严格 Pydantic |
| stdio smoke | 官方 MCP ClientSession 初始化和 `tools/list` | 已采用自动测试 |
| 双语 README | 强项目普遍提供 | 已有，但中文需重写 |
| Demo GIF | 比 MP4 更适合仓库 | 最终 Ready PR 前补充 |
| Web 搜索/数据库/Web UI | 展示效果强，但扩大依赖和范围 | 首次 push 不采用 |

## 6. 其他项目如何说明价值

表达最清楚的项目通常按以下顺序回答：

1. 用户手里有什么输入；
2. 一个具体工作流解决什么问题；
3. 哪些步骤由本地代码确定执行，哪些步骤交给 Hy3；
4. 用户最后能拿到什么文件或结论；
5. 哪些结论不能由工具证明；
6. 如何安装、配置和在两个客户端中复现。

开场效果较好的案例：

- #64：两句话交代“读取什么、输出什么、不做什么”；
- #118：先说明确定性检查，再说明 Hy3 基于证据解释；
- #134：一句话说明输入格式、处理方式和可接入客户端；
- #79：用四条核心能力代替抽象架构术语。

表达不够自然的常见问题：

- 中英文逐句并排，阅读节奏被打断；
- 先讲模型参数和宏大架构，再讲用户能做什么；
- 使用“即插即用、智能化、闭环、赋能”等词，却没有给输入输出；
- 把 mock、协议 smoke、配置示例写成真实 API 或真实客户端验证；
- 只写测试通过数量，不写失败样本、网络条件和已知限制。

## 7. README 常见结构

成熟项目通常包含：

1. 一句话场景说明；
2. Tool 表格；
3. 一张短工作流图；
4. 安装与环境变量；
5. 客户端配置；
6. 可复制的 Tool 调用；
7. 自动测试与真实验证分层；
8. 安全边界；
9. 已知限制；
10. License。

ReproScope 不需要在 README 第一屏解释完整 evidence graph 数据模型。先用一个“论文报告
0.91，本地五次均值 0.876”的例子，用户会更快理解产品价值。

## 8. PR 描述常见结构

清晰的 PR 描述通常按以下结构组织：

- Problem / Why
- Scenario
- What changed
- Tools
- Requirements checklist
- Verification
- Safety and limitations
- Demo

最重要的不是勾满清单，而是标明证据类型。例如：

- “22 tests passed”只证明自动测试；
- “stdio ClientSession listed 5 tools”证明协议链路；
- “TokenHub HTTP 200”证明真实模型链路；
- “CodeBuddy/Cursor 实际调用”才证明客户端集成；
- 配置模板存在不等于客户端验证完成。

## 9. ReproScope 可学习的技术

- 从 #118 学习：确定性证据先于 Hy3 解释；真实在线记录和限制单独成文。
- 从 #64 学习：记录客户端版本、调用命令、超时和数据发送边界。
- 从 #39 学习：评测保留失败样本，分母不隐藏错误案例。
- 从 #14 学习：明确区分实时数据源验证与真实 Hy3 验证。
- 从 #134 学习：README 首屏保持短、具体、可验证。
- 从 #79 学习：用完整用户工作流组织 Demo。

这些设计中，前两项已在本轮通过 `LIVE_VALIDATION_0_5_CN.md` 和 opt-in 在线脚本落地。

## 10. ReproScope 不应照搬的技术

- 不为展示效果增加 Web UI、数据库或大 Agent；
- 不引入通用搜索，避免偏离论文复现证据审计；
- 不在首次 push 提交 MP4、真实论文、真实日志和本地 artifact；
- 不增加“尚未实现”的占位 Tool；
- 不修改仓库根 pyproject、LICENSE 或大段官方 README；
- 不因为竞品测试数量高就扩张到无关评测集；
- 不把“论文造假检测”写成当前能力。

## 11. ReproScope 当前相对优势

1. **完整业务链路**：Claim、指标比较、固定量表、证据图和报告不是彼此独立的 Demo Tool。
2. **确定性数值所有权**：均值、样本标准差、n、绝对差、相对差和最终加权分由 Python 重算。
3. **来源可追踪**：引用、source inventory、内容哈希、run ID 和 artifact lineage 贯穿报告。
4. **unknown-aware**：缺失证据、零分母和未匹配指标不会被强行写成失败或严重差异。
5. **Provider-aware**：TokenHub 与自部署接口的 reasoning 参数形状分别处理。
6. **真实在线闭环**：0.4.0 历史快照已用 TokenHub `hy3` 跑通 5 Tool 工作流。
7. **边界诚实**：评分不声称判断造假、学术不端、创新性或录用价值。

## 12. ReproScope 当前相对缺口

1. 第二 MCP 客户端仍未验证。
2. 最终 GIF/视频尚未录制。
3. CodeBuddy 当前结果是用户声明，本轮没有独立复核客户端截图。
4. 正式中文 README 开场过密，第一屏没有用具体案例解释价值。
5. README 中 TokenHub 示例仍写 `hy3-preview`，而本轮账号实际可用模型为 `hy3`；应说明
   “以账号授权模型为准”，避免暗示已验证 preview。
6. 尚未发布 PyPI，因此 `pip install hy3-reproscope-mcp` 只能描述为发布后用法。
7. 真实在线成功路径没有触发 JSON repair，不能声称 repair 已在线验证。

## 13. 当前 README 表达问题

以下位置指 `mcp_servers/reproscope/README_CN.md`。本轮不直接重写正式 README。

| 位置 | 问题 | 改写方向 |
| --- | --- | --- |
| 开头第一段 | 一句话同时塞入 Hy3、解析、统计、证据、量表、图和报告 | 拆成“做什么”和“如何保证数字可核验”两段 |
| Tool 表格后的三段 | 细节密集，用户尚未看到具体例子 | 将 lineage 和 graph 细节后移到“结果为何可追踪” |
| “综合评价” | 容易被理解为对论文整体价值裁决 | 改为“评估当前材料对复现可靠性和实验严谨度的支持程度” |
| TokenHub 示例 | 固定写 `hy3-preview` | 写成 `hy3`，并说明可替换为账号已授权模型 |
| Demo | 全是参数，没有先给预期结果 | 先写 0.91 与 0.876 的示例，再给完整调用 |
| 量表章节 | 权重先出现，解释后出现 | 先说明缺证据不计零分，再列权重 |
| 开发验证 | 自动测试与真实在线证据混在相邻段落 | 链接 `LIVE_VALIDATION_0_5_CN.md`，明确三类证据 |
| 安全边界 | 只有尾部说明远端数据发送 | 在配置前增加简短数据提示 |
| 中文术语 | `Artifact lineage`、`Claim-Evidence-Result Graph` 连续出现 | 首次给中文解释，后续保留短英文名 |
| 当前状态 | 没有说明第二客户端和 GIF 待完成 | 在验证矩阵中明确，不把配置示例写成通过 |

代表性改写：

```text
Hy3 ReproScope 用来比较论文报告的实验结果与本地复现实验结果。
它读取论文、CSV 和日志，提取论文主张，重新计算指标差异，并生成带来源说明的 Markdown 报告。

例如，论文报告准确率 0.91，而五次本地实验均值为 0.876。ReproScope 会保留论文原文位置，
用 Python 计算均值和差值，并把缺失的随机种子、置信区间和环境信息单独列出。
```

## 14. README 中文写作大纲

现有 `docs/README_TEMPLATE_CN.md` 可作为正式改写底稿。推荐最终顺序：

1. 一句话介绍：2 至 3 句，说明输入和输出。
2. 为什么做：只讲论文设置分散、结果格式不同、人工比较易错、LLM 可能算错数字。
3. 一个具体例子：论文值 0.91、本地均值 0.876、缺失信息是什么。
4. 当前功能：按用户动作列 6 至 8 条，不先讲类和模块。
5. MCP Tools：表格列作用、输入、输出、是否调用 Hy3、是否本地计算。
6. 工作流：一张 Mermaid 图。
7. Hy3 与 Python 分工：两列表格。
8. 支持的文件：区分完整支持、文本提取和不支持。
9. 安装：源码安装；PyPI 未发布时不要写成已经可用。
10. 环境变量：把远端数据提示放在表格前。
11. 客户端配置：CodeBuddy/WorkBuddy 在前，Cursor/Cline 在后。
12. 快速使用：给完整 5 Tool 顺序和预期输出。
13. 输出工件：路径、来源、run ID、哈希和 warning。
14. 测试与验证：自动测试、真实 Hy3、CodeBuddy、第二客户端四行矩阵。
15. 安全边界：路径、密钥、提示词注入、数据发送。
16. 已知限制：不判断造假、不执行代码、不支持 OCR、不证明任意论文可复现。
17. 后续计划：第二客户端、GIF、更多合成案例；长期 Profile 只简述。
18. 项目目录。
19. License。

每节的详细写作问题、建议篇幅和禁用声明见
[`README_TEMPLATE_CN.md`](README_TEMPLATE_CN.md)。

## 15. 结论

当前竞品不再是“7 个简单 MCP Demo”，而是至少 28 个符合筛选条件的公开 PR。强项目的共同点
不是 Tool 多，而是：

- 场景具体；
- 本地确定性处理和 Hy3 推理边界清楚；
- 有真实协议、API 和客户端证据；
- 安全限制可验证；
- README 承认未完成项。

ReproScope 已在证据追踪、确定性指标、unknown 语义和完整报告链路上形成明显差异。首次
push 前最重要的工作不是继续加功能，而是保留本轮数值修复、在线验证和清晰文档；第二客户端
与 GIF 放在 Draft PR 后、Ready PR 前完成更合理。
