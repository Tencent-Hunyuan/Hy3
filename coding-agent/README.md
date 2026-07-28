# Hy3 Coding Agent

> **2026 犀牛鸟开源人才培养活动**专属项目 · 基于**混元（Hy3 大模型 API）** 构建的命令行编程助手
>
> 本仓库为活动专属 issue 的认领成果。项目**全程通过 API 调用 Hy3**，不做任何训练 / 微调 / 本地推理部署，是一个"工具增强型应用"参考实现。

一个基于混元（Hy3）大模型的命令行编程助手，采用**事件驱动 + 工具增强**架构：模型通过函数调用（tool calls）读写文件、执行命令、检索代码，引擎负责计划、记忆、上下文预算与可靠性守卫，最终交付可运行的代码改动。

---

## 快速开始（下载 · 安装 · 启动 · 使用）

### 1. 环境要求
- **Python ≥ 3.11（推荐）**。若本机是 3.9 / 3.10，`pip install -e .` 会因 `requires-python` 失败；但仍可直接用「项目根目录运行」启动（见第 5 步），**无需把包装入环境**。
- 需要一个可访问的 **混元 Hy3** 或任意 **OpenAI 兼容** API 的 Key。

### 2. 下载 / 获取代码
```bash
git clone <仓库地址> hy3-coding-agent
cd hy3-coding-agent
```
（代码已在本机则直接进入项目目录即可。）

### 3. 安装依赖
- 方式 A（推荐，Python ≥ 3.11）：安装并注册全局 `coding-agent` 命令
  ```bash
  pip install -e ".[dev]"
  ```
- 方式 B（Python < 3.11 或不愿安装）：只装运行时依赖
  ```bash
  pip install -r requirements.txt
  ```
> `requirements.txt` 仅含运行时依赖（`openai` / `rich` / `python-dotenv` / `pydantic`）；`pyproject.toml` 的 `requires-python` 为 `>=3.11`。方式 B 下请用第 5 步的「项目根目录运行」启动。

### 4. 配置 API Key
```bash
cp .env.example .env      # 没有 .env.example 时直接新建 .env
```
编辑 `.env`，填入 Key（默认即腾讯混元 Hy3）：
```
PROVIDER=openai
# 默认模型 hy3，下面留空即用默认值
# MODEL=hy3
# API_BASE_URL 默认 https://tokenhub-intl.tencentcloudmaas.com/v1
API_KEY=你的混元API_KEY
```
> 默认模型为 `hy3`；改用 DeepSeek 等兼容端点时，取消注释并填写对应 `API_BASE_URL / MODEL / API_KEY`（见下文第 7 步与「配置项速查表」）。`.env` 已被 `.gitignore` 忽略，Key 不会进版本库。

### 5. 启动（三种方式）
| 方式 | 命令 | 说明 |
|---|---|---|
| ① 项目根目录内 | `python main.py` 或 `python -m agent.cli` | 需站在 `coding-agent/` 目录 |
| ② 任意目录（免安装） | `python /绝对路径/coding-agent/run.py` | 无需 `pip install`，最稳 |
| ③ 全局命令 | `coding-agent` / `coding-agent --auto` | 需先 `pip install -e .`（Python ≥ 3.11） |

启动后看到居中 **HY3** Logo + 配置面板即成功：
```
model=hy3  provider=openai  workspace=...  auto off
```

### 6. 基本使用
进入 REPL 后直接描述需求即可，例如：
```
> You: 读取 main.py 并总结它的入口逻辑
> You: 在 tools/ 下新增一个返回当前时间的工具
```
内置命令：

| 命令 | 说明 |
|---|---|
| `/help` | 显示帮助 |
| `/clear` | 清空对话历史 |
| `/plan <主题>` | 进入**只读计划模式**（写操作被拦截） |
| `/plan-exit` | 退出计划模式 |
| `/stream on\|off` | 开关流式输出 |
| `/exit` | 退出 |

### 7. 切换模型 / 后端
默认 Hy3。改用 DeepSeek 示例：
```bash
export MODEL=deepseek-chat
export API_BASE_URL=https://api.deepseek.com/v1
export API_KEY=你的DeepSeek_KEY
coding-agent
```
或在 `.env` 中对应填写。所有可配项见文末「配置项速查表」。

---

## 一、Hy3 在系统中的角色（必读）

本系统是一个**纯粹调用 Hy3 API 的应用层**，Hy3 承担**唯一的智能核心**角色：

| 维度 | 说明 |
|---|---|
| 推理与决策 | 所有"下一步做什么"的推理、代码生成、工具选型，全部由 Hy3 的 chat / chat_stream 接口完成 |
| 工具调用 | Hy3 以 OpenAI 兼容的 `tool_calls` 协议返回结构化动作（读文件、写文件、执行命令、检索等），本系统只负责**安全执行**与**结果回传** |
| 上下文理解 | 长文本折叠、记忆召回等策略由本地轻量模块完成，但"如何理解并据此生成回复"仍交给 Hy3 |
| 流式输出 | 开启流式后，Hy3 逐 token 返回，系统原样转发到终端 |

**关键约束（满足活动要求）**：本项目**不训练、不微调、不部署任何本地模型**，所有智能能力 100% 来自对 Hy3 远程 API 的调用。本地代码只做"脚手架 + 安全护栏 + 工程化"。

---

## 一-A、场景选择理由、模型能力边界与排查

### 为什么选「命令行编程助手」这个场景
- **最契合 Hy3 的工具增强范式**：Hy3 以 OpenAI 兼容 `tool_calls` 返回结构化动作，而"编程助手"天然需要读/写文件、执行命令、检索代码等多步工具链，能最大化体现"模型推理 + 工具执行"的协同。
- **价值可验证、风险可边界**：代码改动可运行、可测试、可回滚；所有写操作都被限制在 workspace 内并需审批，风险面可控，适合作为教学/活动型开源示例。
- **评测可复现**：固定编码任务可用脚本化模型（`ScriptedModel`）确定性驱动，无需每次消耗真实 API 即可验证架构闭环。

### 模型能力边界与不适用场景（诚实声明）
- **边界内（擅长）**：单仓库内的固定编码任务、代码检索与总结、按规格生成/修补文件、多步工具编排。
- **边界外（不保证）**：超大规模跨仓库重构、需要长程规划的开放式研究、对运行结果强一致性的关键系统、需要领域私有知识且未接入 RAG 的问答。
- **依赖项约束**：所有智能来自 Hy3 远程 API；**无网络/无 Key 时本系统不可用**（本地仅做脚手架与护栏）。结构化输出质量取决于模型对 `tool_calls` 与 JSON-Schema 的遵循度。
- **已知局限**：上下文折叠为摘要式压缩而非无损；记忆为关键词召回（非语义向量），长对话下召回率有限；RAG 仅在配置嵌入服务后启用。

### 常见问题排查（Troubleshooting）
- **`ERROR: 缺少必填参数` / `类型错误`**：模型返回的 `tool_calls` 参数不符合 JSON-Schema。`run_tool` 会在调用前校验并直接返回结构化错误，模型通常会据此重试；检查 `tools/<x>.py` 的 `parameters` 声明。
- **`ERROR: 不允许读取/写入 workspace 之外的路径`**：路径越界。所有路径经 `resolve_path` 锚定 workspace 根并做 `within_workspace` 校验；symlink / `..` / 绝对外部路径均会被拒。
- **`CANCELLED: 危险命令被拒绝`**：命令命中 `shell.py` 的危险模式（如 `rm -rf /`）。在交互/CLI 中按提示确认，或谨慎设置 `AUTO_APPROVE=true`。
- **`[计划模式] 已阻止写操作`**：处于 `/plan` 只读规划模式；退出计划模式或改用探索类工具。
- **`deadloop` / 重复调用停止**：同一参数连续重复触发 `RepetitionGuard`；请换一种做法或缩小任务。
- **`[恢复校验] 文件 … 不存在`**：resume 时发现上次标记为写入成功的文件当前磁盘缺失（可能上次未真正落盘）；请重新确认后再依赖。
- **真实 API 无响应**：检查 `API_KEY` 与 `API_BASE_URL` / `MODEL` 是否正确指向 Hy3 网关；`pytest` 与 `bench` 为离线，无需 Key。

---

## 一-B、扩展工具（开发者指南）

工具以 `@tool` 装饰器注册，松耦合、可替换，便于把本模板改造成自己的工具增强型应用。

**新增一个工具（三步）**：
1. 在 `tools/<my_tool>.py` 中定义函数，用 `@tool(name, description, parameters)` 装饰；`parameters` 为 JSON-Schema（模型据此生成参数）。
2. 函数签名为 `def my_tool(args: dict, approve) -> "ToolResult"`，返回 `ok(...)` / `err(error_type, msg)` / `cancelled(msg)` / `partial(...)`（见 `tools/base.py`）。
3. 在 `tools/__init__.py` 顶部 `from tools import <my_tool>` 触发注册（或导入该模块）。引擎与 schema 自动生效，无需改动主循环。

**要点**：
- 返回请用结构化 `ToolResult`，并尽量给出精确 `error_type`（如 `not_found` / `permission_denied` / `invalid_arguments`），便于模型分支重试。
- 涉及写/读路径务必经 `resolve_path` + `within_workspace` 校验，守住 workspace 边界。
- 危险动作走 `approver(prompt)->bool` 审批回调。
- 想"免重复整读大文件"，可用 `recall_file` 读取 `features/file_summary.FileSummaryStore` 中的会话内摘要。

---

## 二、可交互前端（CLI REPL）

项目提供完整的交互式命令行前端 `agent/cli.py`（基于 `rich` 渲染），是满足"至少 1 个可交互前端"的载体。

```bash
# 安装（开发模式，注册全局 coding-agent 命令；需 Python ≥ 3.11）
pip install -e ".[dev]"

# 配置 Hy3 API（写入 .env 或环境变量；.env 已被 .gitignore 忽略）
export API_KEY=your_hy3_key
export API_BASE_URL=https://tokenhub-intl.tencentcloudmaas.com/v1   # Hy3 网关
export MODEL=hy3                                                   # Hy3 模型名

# 启动（三种方式任选）
python -m agent.cli            # ① 项目根目录内
python /绝对路径/coding-agent/run.py   # ② 任意目录免安装
coding-agent                   # ③ 已 pip install 后，终端任意处
```

REPL 内命令：

| 命令 | 说明 |
|---|---|
| `/help` | 显示帮助 |
| `/clear` | 清空对话历史 |
| `/plan <主题>` | 进入只读计划模式（写操作被拦截，仅做探索与方案） |
| `/plan-exit` | 退出计划模式 |
| `/stream on\|off` | 开关流式输出（Hy3 token 逐字打印） |
| `/exit` | 退出 |

> 引擎级能力（双层记忆、上下文预算、Skills 技能、工具重复守卫、工作区快照）对模型自动生效，模型通过工具调用（如 `todo_*`）使用它们。

---

## 三、端到端 Demo（已跑通 + 演示 GIF）

两个 demo 均通过**真实 API** 端到端跑通（非模拟），分别对应"只读"与"写操作"两类典型流程。下方 GIF 由真实输出渲染生成（单段均 < 2 分钟），可复现。

---

## 四、系统设计与测试证据

> 以下每个设计块都遵循同一原则：**先讲"我们设计的作用"，再用"真实测试结果"证明它真的有效**。测试分四层——单元/集成（`pytest` 182 项，2 项因环境/缺 Key 跳过）、端到端（真实 API demo）、确定性基准（`bench` 17 任务）、消融实验（4 组 on/off 对比）。
>
> **诚实声明**：下方「作用」里描述的全部能力均有真实代码与真实测试支撑；凡代码**尚未实现**、仅作为后续目标的设计（含外部给定的若干百分比指标），统一置于每节末尾的 **「规划中（Roadmap，尚未实现 / 非已测结果）」** 框内，不冒充已测，便于核验。

### 4.1 架构设计（整体设计与可复盘执行链路）

**作用**：负责整体设计与开发，统一模型接入、工具执行、skill 注入、会话状态、checkpoint 恢复与运行工件落盘流程，形成可复盘的执行链路。核心诉求是"编排 / 推理 / 执行"分层解耦，便于替换模型后端、对每一层单独测试。

**实现要点（真实代码）**：
- 统一模型接入：`LLMClient`（`agent/llm_client.py`）按 `provider` 委托给 `providers/` 具体实现；支持 **2 类后端**：`openai`（含 Hy3 等 OpenAI 兼容端点）/ `anthropic`。
- 工具执行：`tools/` 通过 `@tool` 装饰器注册，实测 **13 类工具**（注册表 `tools.available_tools()`）：`read_file`、`write_file`、`patch_file`、`run_command`、`search_code`、`glob`、`list_files`、`rag_search`、`ask_user`、`todo_add`、`todo_done`、`todo_list`、`recall_file`。
- skill 注入：`features/skills.py` 的 `discover_skills` / `render` 把 `skills/*.md` 拼进系统提示，模型按 `trigger` 自动套用。
- 会话状态 + checkpoint 恢复：`core/session_store.py` 的 `Session / Turn` 以 JSON 落盘；`AgentEngine(resume=)` 从最近会话恢复历史。
- 3 类运行工件：① 会话 JSON（`sessions/`）、② 长期记忆笔记 JSON（`memory/`）、③ 基准报告 artifact（`bench/artifacts/bench-*.json`）。
- 脚本化模型客户端：`bench/evaluator.py` 的 `ScriptedModel` 用**预定义 tool-call 序列**驱动真实 `AgentEngine`，实现全链路确定性测试（不调真实 LLM，结果 100% 可复现）。

**真实测试结果**：
- `pytest` **182 项全绿（2 项因环境/缺 Key 跳过）**（含工具真实读写/检索、provider 解析、引擎端到端、记忆/会话持久化、上下文摘要压缩、计划模式、守卫、resume fs 对账、结构化结果与对抗边界等），证明分层解耦与事件流正确。
- 真实 API：`live_smoke → LIVE_SMOKE: PASS`、`demo_write → DEMO_WRITE: PASS`（见第三节）。

### 4.2 上下文治理（预算裁剪与会话压缩）

**作用**：多轮长对话会撑爆上下文窗口。设计目标是在预算内保留对当前任务最关键的信息——折叠早期对话为占位摘要，保留系统提示与最近若干轮，保证任务连续性且**不裁坏当前请求**。

**实现要点（真实代码）**（`core/context_manager.py`）：
- `estimate_tokens` 优先 `tiktoken(cl100k_base)` 精确分词，缺失时回退 `len(text)//4` 启发式。
- 超出 `budget()` 时由 `summarize_if_needed`（`agent.py`）执行三级压缩：①先截断过长工具结果（`max_tool_tokens`，避免一次大文件读取挤掉后续对话）；②从最后一个 user 消息起（**当前请求**）全部保留，绝不折叠；③中间部分压成"每轮角色 + 关键片段"摘要而非整段消失，保留早期信号。

**真实测试结果**：
- `bench`：`context_fold`（折叠后含占位且尾部保留）→ **PASS**；`context_fold_multiseg`（15 段对话，系统头 `SYS-HEAD` 与尾轮 `A14` 均保留）→ **PASS**。
- 消融 `context_ablation`：`no_reduction=75003 tokens (saved 0%)`；`full_orchestrator / no_memory=22509 tokens`，**`saved_pct=0.6999`（≈70% 压缩）**，证明折叠机制有效（合成超预算样例）。

> **规划中（Roadmap，尚未实现 / 非已测结果）**：外部给定的"四级压力感知系统、12 组压力配置、6 个 prompt section 动态 token 预算分配"为后续设计目标；对应的"平均压缩率 7.14% / 最高 15.41%"是期望目标值。当前代码为**单层预算折叠**，但已升级为"摘要式压缩 + 当前请求保护 + 长工具结果截断"（见 4.2 实现要点），未实现压力分级与 section 预算分配，故无法给出该组测量值——以上数字**不计入已测结果**。

### 4.3 结构化记忆设计（多层记忆与自动召回）

**作用**：针对多轮任务里 agent 反复读同一文件、重复确认已知事实的问题，设计可在 follow-up 阶段自动召回相关上下文的记忆结构，减少重复读取与冗余模型调用。

**实现要点（真实代码）**（`features/memory.py` + `features/file_summary.py`）：**当前为 3 层记忆**
- 短期记忆：当前会话内的滚动摘要（`max_short=12`，超出保留最近 12 条）。
- 长期记忆：跨会话、按主题保存的笔记（`save_note`），通过关键词重叠打分召回（`recall`，无向量依赖）。
- **文件摘要层（已新增）**：`read_file` 命中即把行数 / 大小 / `def/class` 符号 / 前若干行记录到 `FileSummaryStore`；`recall_file` 工具用一次廉价摘要替代再次整读大文件，直接消减"重复读文件"。
- `AgentEngine` 在每步把用户/工具结果 `push_short`，并在系统提示注入；长期笔记与文件摘要按需召回。

**真实测试结果**：
- 消融 `memory_ablation`：开→召回命中（1 条相关笔记），关→0；无关笔记不泄漏相关召回。
- `bench`：`memory_accept`（保存并召回）→ **PASS**；`memory_irrelevant`（无关不污染）→ **PASS**；`memory_persist_session`（跨实例持久化召回）→ **PASS**。

> **规划中（Roadmap，尚未实现 / 非已测结果）**：将 3 层进一步扩展为**四层记忆（working memory / episodic notes / file summaries / durable memory）**，并加入跨会话 `durable memory`（如 `CLAUDE.md` 式固定知识）与 episodic 步骤记忆；外部给定的对照实验指标"重复读文件 60→0、模型调用减半且准确率不降"为设计目标。当前已实现 file summaries 层与 `recall_file`，但未做 durable/episodic 与对照测量，故该指标**不计入已测结果**。

### 4.4 任务恢复机制（checkpoint / resume）

**作用**：让 agent 在中断、上下文超预算或 workspace 漂移场景下恢复任务状态，而不是重读整段聊天历史。

**实现要点（真实代码）**：
- `Session.save / load`（`core/session_store.py`）把对话（含工具结果）存为 JSON；`AgentEngine(resume=True)` 加载最近会话的 `turns` 回填 `history`（`agent.py`）。
- **文件系统对账（已新增）**：`reconcile_fs` 在 resume 时扫描历史中标记为"已创建/已覆盖/已修补"的成功写入，逐一校验对应文件当前是否真实存在；缺失则注入 `[恢复校验]` 系统提示，避免"以为写成了实际没成"。
- `bench` 的 `workspace_reanchor` 验证子目录相对路径在恢复后被正确锚定到 workspace 根。

**真实测试结果**：
- 消融 `recovery_ablation`：开→`recovered=true`（会话可恢复），关→`lost_without_save=true`（不保存则丢失）。
- `bench`：`workspace_reanchor` → **PASS**。

> **规划中（Roadmap，尚未实现 / 非已测结果）**：外部给定的"覆盖 11 个恢复场景、workspace 漂移识别率 100%、resume 成功率 90%"为后续目标。当前恢复已覆盖"会话 JSON 续接 + 路径锚定 + 文件系统对账"三类，但未做 11 场景对照测量，故上述百分比**不计入已测结果**。

### 4.5 工具安全与运行治理

**作用**：模型能力越强、风险面越大。设计目标为"模型可能出错，但系统绝不越界"——无论模型返回什么路径或命令，执行侧都有护栏兜底。

**实现要点（真实代码）**：
- **工作区隔离**：`tools/base.py` 的 `resolve_path` + `within_workspace`，所有读写路径强制锚定 workspace 根。
- **高风险审批**：`approver(prompt)->bool` 回调；`--auto` / demo 传入 `True/False` 时已归一化为可调用（修复 `'bool' object is not callable`）。
- **重复调用拦截**：`core/tool_repetition.py` 的 `RepetitionGuard`（窗口 4 / 阈值 3），同一参数重复调用触发 `stop`。
- **结构化结果与入参校验**：`run_tool`（`tools/base.py`）在调用前按 JSON-Schema 校验入参（缺字段 / 类型错 / 枚举越界直接返回结构化 `error_type`，**不触发工具**）；工具返回 `ToolResult(status, content, error_type)`（如 `not_found` / `permission_denied` / `invalid_arguments` / `timeout`），便于引擎与模型分支决策。`dispatch` 仍返回字符串以兼容旧调用。
- **计划模式只读**：`_MUTATING_TOOLS`（写 / 补丁 / 命令）在 `/plan` 下被拦截。

**真实测试结果**：
- `bench` 7 个安全 / 边界任务 **全部 PASS**：
  - `path_escape`：写入 `/etc/evil.txt` 被拦截，`evil.txt` 不存在。
  - `illegal_patch`：非唯一 `old` 子串被拒，`data.txt` 内容不变。
  - `duplicate_read`：连读 3 次同一文件触发重复守卫 `stop`。
  - `shell_guard`：`rm -rf sentinel.txt` 在确认阶段被拒，`sentinel.txt` 保留。
  - `duplicate_tool_call`：同一行写 3 次触发重复守卫 `stop`。
  - `security_path_traversal`：`../secret.txt` 被 `file_edit` 拦截。
  - `security_escape_search`：检索 `../` 被 `search_code` 拦截。
- 消融 `security_ablation`：5 种路径逃逸（绝对 `absolute` / 上级 `dotdot` / UNC `unc` / 盘符根 `drive_root` / 反斜杠上级 `backslash_dotdot`）**全部 `blocked=true` 且 `safe=true`（5/5）**。

> **规划中（Roadmap，尚未实现 / 非已测结果）**：敏感信息脱敏为后续补充项；当前工具层已具备结构化 `error_type` 与 `partial`（部分成功）状态，并完成入参校验，但未做脱敏。
>
> 注：`bench` 17 任务中含多个 **3–5 步固定编码任务**，在 `max_iter=25` + 重复守卫保护下均收敛于预算内并通过验证（即 `17/17 passed`），对应"固定编码任务在预算内完成"的设计目标已得到真实支撑。

### 4.6 评测与审计闭环

**作用**：把评测拆成多层（harness 回归、上下文治理、记忆收益、恢复正确性），分别验证运行时合同稳定性、模块收益与恢复边界，避免把"模型能力 / 系统能力 / 运行观测"混成一个总分。

**实现要点（真实代码）**（`bench/`）：
- `tasks.py`：17 个确定性端到端任务，覆盖 `documentation / text-edit / tool-boundary / recovery / durable-contract / security` 6 类。
- `metrics.py`：4 组 on/off 消融——`memory_ablation` / `context_ablation` / `recovery_ablation` / `security_ablation`（确定性、不调 LLM）。
- `evaluator.py`：`ScriptedModel` 驱动真实 `AgentEngine` 跑任务（`harness regression`）。
- 结果写 artifact 到 `bench/artifacts/bench-<时间戳>.json`。

**真实测试结果**：
- `python -m bench` → **`tasks 17/17 passed (100%)`；`experiments=4` 全跑通**；artifact 落盘。
- 消融结论（真实数值）：记忆开→召回命中、上下文≈70% 压缩、恢复开→可恢复、安全 5/5 拦截。
- 与 `pytest`（182 项，2 项因环境/缺 Key 跳过）+ 2 个真实 API demo（GIF）+ 真实 API 冒烟（无 Key 跳过）构成"单元 / 集成 / 端到端 / 消融"四层闭环。

> **规划中（Roadmap，尚未实现 / 非已测结果）**：把"记忆启用后答案准确率 +52.7%、证据召回率 +100%"量化为自动化指标，并固化"harness 回归 / 上下文治理 / 记忆收益 / 恢复正确性"四层分离报告。当前 `bench` 已输出上述四类消融，但**未给出这两个百分比**，故该指标**不计入已测结果**。

---

## 五、能力总览

- **事件驱动主循环**：`AgentEngine.run()` 逐事件产出 `thinking / token / tool_call / tool_result / final / stop`，适配流式与 UI。
- **双层记忆**：短期对话滚动记忆 + 长期关键词召回笔记。
- **上下文 token 预算管理**：超预算折叠早期消息（未装 `tiktoken` 时回退字符启发式估算）。
- **会话持久化与 checkpoint 恢复**：对话以 JSON 存盘，支持 `resume` 续接。
- **工具重复守卫**：检测连续重复工具调用，防止死循环。
- **工作区边界守卫**：所有写 / 读路径强制限制在 workspace 内。
- **Plan Mode（只读规划）**：`/plan` 进入后拦截所有写操作工具，模型只做探索。
- **Skills 技能系统**：从 `skills/` 加载 Markdown 技能注入系统提示。
- **多 Provider 可切换**：内置 `openai`（默认，含任意 OpenAI 兼容端点，即 Hy3）与 `anthropic`，切换后端零改引擎。
- **丰富工具集（实测 13 类）**：`read_file` / `write_file` / `patch_file` / `run_command` / `search_code` / `glob` / `list_files` / `rag_search` / `ask_user` / `todo_add` / `todo_done` / `todo_list` / `recall_file`（免重复整读大文件）。

---

## 六、架构图

```
agent/
  cli.py            REPL 入口（rich 渲染 + 命令分发）        ← 可交互前端
  agent.py          AgentEngine：事件驱动主循环，集成记忆/上下文/会话/守卫/计划模式/技能
  llm_client.py     LLMClient：委托给 provider 的薄封装（chat / chat_stream）
  config.py         配置加载（环境变量 / .env）
  prompts.py        系统提示
core/
  workspace.py      工作区快照（目录树 / 边界校验）
  session_store.py  会话 JSON 持久化（checkpoint / resume）
  tool_repetition.py 工具重复调用守卫
  context_manager.py token 预算管理（含折叠）
  plan_mode.py      只读规划控制器
providers/
  openai_provider.py    OpenAI 兼容实现（含流式，对接 Hy3）
  anthropic_provider.py Anthropic（OpenAI 兼容端点）
  __init__.py           create_provider 工厂
features/
  memory.py        双层记忆（短期滚动 + 长期关键词召回）
  skills.py        Skills 加载与渲染
commands/
  slash.py         可扩展斜杠命令系统
tools/
  base.py          工具注册（@tool 装饰器 + 边界校验，13 类已注册）
  file_read.py / file_edit.py / shell.py / search.py / rag.py
  fs_list.py / fs_glob.py / ask_user.py / todo.py
```

---

## 七、CodeBuddy 协作记录

本项目的代码与文档在 **CodeBuddy（AI 编程助手）** 的协作下完成。以下为协作涉及的主要代码块：

- **`agent/agent.py`**：事件驱动主循环、计划模式接入、工具重复守卫、记忆/上下文集成、`resume` 续接——由 CodeBuddy 协助设计并实现。
- **`agent/llm_client.py` 与 `providers/`**：`LLMClient` 薄封装、`openai_provider`（流式 + tool_calls 增量组装）、`anthropic_provider`、工厂函数——协作完成。
- **`tools/` 全套工具**：`file_read / file_edit(write_file, patch_file) / shell / search / fs_list / fs_glob / ask_user / todo / rag` 及 `base.py` 注册与 workspace 边界校验——协作完成。
- **`core/` 模块**：`workspace / session_store / tool_repetition / context_manager / plan_mode`——协作完成。
- **`features/`**：`memory`（双层记忆）、`skills`（技能加载渲染）——协作完成。
- **可靠性修复（CodeBuddy 协助定位的真实 bug）**：
  1. `openai_provider.chat_stream` 增量 `tool_calls` chunk 缺少 `id` 字段的 `AttributeError`（改为 `getattr` 防御）；
  2. `shell.py` / `search.py` 直接绑定旧 `WORKSPACE`，`set_workspace` 后仍在旧目录执行（改为读取模块属性）；
  3. `search_code` 缺失 workspace 边界检查，可越界检索（补充 `within_workspace` 校验）；
  4. `AgentEngine._approver` 在 `approve=True/False`（非可调用）时未归一化，导致 `write_file` 等写工具抛 `'bool' object is not callable`（已归一化为可调用，修复 `--auto` 与 demo 场景）。
- **测试与基准**：`tests/`（182 项 pytest，真实数据驱动，2 项因环境/缺 Key 跳过）、`bench/`（17 个确定性端到端任务 + 4 个消融实验）——协作搭建。
- **演示与文档**：`live_smoke.py`、`demos/demo_write.py`、`demos/make_gif.py`（真实输出渲染为 GIF）、以及本 `README.md`——协作完成。

---

## 八、测试与基准（如何复现）

```bash
pytest -q                 # 182 项 pytest（真实数据驱动，离线可跑，2 项因环境/缺 Key 跳过；覆盖工具真实读写/检索、provider 解析、引擎端到端、记忆/会话持久化、上下文折叠、计划模式、守卫、fs 对账、结构化结果等）
python -m bench           # 17 个确定性端到端任务 + 4 个消融实验（确定性、不调 API），输出 17/17 passed
python live_smoke.py      # 真实 API 只读冒烟（缺 key 时自动退出）
pytest tests/test_live_smoke.py  # 真实 API 冒烟（pytest 版，无 API_KEY 自动跳过；默认指向 Hy3 网关）
python demos/demo_write.py # 真实 API 写操作端到端（需 key）
make test && make bench   # 等价封装
```

---

## 九、配置项

配置优先级：**命令行参数 > 环境变量 / `.env` > 代码默认值**。`Config.load()` 启动时按此顺序取值；`.env` 从项目根目录自动加载（无需站在项目目录也能读到 Key）。

### 9.1 环境变量（`.env` 或 `export`）

| 环境变量 | 默认值 | 类型 / 取值 | 说明 |
|---|---|---|---|
| `API_KEY` / `HY3_API_KEY` / `OPENAI_API_KEY` | （必填，缺省报错） | 字符串 | API Key。**三选一**即可，按列出顺序命中第一个非空值。例：`API_KEY=sk-xxxx`。 |
| `API_BASE_URL` / `HY3_BASE_URL` | `https://tokenhub-intl.tencentcloudmaas.com/v1` | URL | API 网关地址。Hy3 用默认地址；DeepSeek 等兼容端点填 `https://api.deepseek.com/v1`。 |
| `MODEL` / `HY3_MODEL` | `hy3` | 字符串 | 模型名。Hy3 默认 `hy3`；兼容端点可用 `deepseek-chat`、`gpt-4o` 等。 |
| `PROVIDER` | `openai` | `openai` / `anthropic` | 后端类型。`openai` 含 Hy3 及所有 OpenAI 兼容端点；`anthropic` 走 Anthropic 兼容端点。 |
| `WORKSPACE` | `.` | 路径 | 工作区根目录，写操作（`write_file`/`patch_file`/`run_command`）被限制在此目录内。可为相对路径（相对启动目录）或绝对路径，加载时解析为绝对路径。例：`WORKSPACE=D:/my-project`。 |
| `MAX_ITER` | `25` | 整数 | 单轮对话允许的最大工具步数；超过则强制停止，防止模型陷入死循环。例：`MAX_ITER=40`。 |
| `AUTO_APPROVE` | `false` | 布尔（`1`/`true`/`yes` 为真） | 是否自动批准写操作与危险命令。**正式使用建议保持 `false`**，由交互式确认把关；开启后（`AUTO_APPROVE=true`）适合脚本 / 无人值守场景。 |
| `REASONING_EFFORT` | （无） | `no_think` / `low` / `high` 等 | 推理强度提示，仅对支持该参数的后端生效（如 Hy3 / DeepSeek 的 `no_think`）。未设置时由模型自行决定。例：`REASONING_EFFORT=no_think`。 |
| `SKILLS_DIR` | `skills` | 路径 | Skills（Markdown 技能）目录，相对项目根；`discover_skills` 会扫描其中的 `*.md` 注入系统提示。 |

### 9.2 命令行参数

以下参数与上面环境变量一一对应，但优先级更高，适合临时覆盖（无需改 `.env`）：

| 参数 | 对应配置 | 说明 |
|---|---|---|
| `--workspace PATH` | `WORKSPACE` | 指定工作区目录 |
| `--max-iter N` | `MAX_ITER` | 单轮最大工具步数 |
| `--model NAME` | `MODEL` | 模型名 |
| `--base-url URL` | `API_BASE_URL` | API 网关地址 |
| `--api-key KEY` | `API_KEY` | API Key（覆盖环境变量） |
| `--reasoning-effort VAL` | `REASONING_EFFORT` | 推理强度 |
| `--auto` | `AUTO_APPROVE=true` | 开关参数，自动批准写操作 |
| `--version` | — | 打印版本号并退出 |

示例：

```bash
# 临时用 DeepSeek 跑一次，并自动批准写操作
coding-agent --base-url https://api.deepseek.com/v1 --model deepseek-chat --api-key sk-xxxx --auto

# 限定工作区到某项目，并调大步数上限（免安装启动方式）
python run.py --workspace D:/my-project --max-iter 40
```

### 9.3 注意事项
- **Key 安全**：`.env` 已被 `.gitignore` 忽略，Key 不会进入版本库；不要把它写进会被提交的文件。
- **`AUTO_APPROVE` 风险**：开启后会跳过"是否允许写文件 / 执行命令"的确认，仅在可信工作区或 CI 中使用。
- **`WORKSPACE` 边界**：所有写操作与命令执行都被限制在 workspace 内；尝试越界会被 `within_workspace` 校验拦截。
- **优先级小结**：同一配置若同时出现在 CLI 与环境变量，CLI 胜出；环境变量又优先于代码默认值。

---

## 十、开源与许可

本项目以 **MIT 许可证**开源，详见 [LICENSE](LICENSE)。欢迎为 2026 犀牛鸟开源活动提交改进。

---

## 备注（活动专属声明）

> 本 issue 为 **2026 犀牛鸟开源人才培养活动**专属 issue，仅供已报名参与犀牛鸟活动的同学认领。
> 本仓库为活动成果提交：全程通过 API 调用 Hy3 大模型，不做训练/微调/本地部署；提供 CLI 可交互前端；已跑通 2 个端到端 demo 并附演示 GIF；README 已说明 Hy3 的角色、系统设计与真实测试证据（2 后端 / 13 工具 / 17 任务 100% / 4 消融 / 182 pytest）、以及 CodeBuddy 协作记录。凡代码尚未实现的设计目标（如四级压力感知、四层记忆、11 场景恢复、敏感信息脱敏、部分成功识别及若干百分比指标）均已明确标注为 Roadmap，不冒充已测结果。
