# Learning Agent：由 Hy3 驱动的个人学习 Agent Harness

> 一个会澄清目标、制定并维护学习计划、检查真实学习证据，并在后台自主判断是否需要提醒的个人学习 Agent。

- 对应任务：[Issue #4 · Build a vibe-coded application powered by Hy3](https://github.com/Tencent-Hunyuan/Hy3/issues/4)
- 完整开源仓库：[zmuxuny/hy3-learning-agent](https://github.com/zmuxuny/hy3-learning-agent)
- 提交 PR：[Tencent-Hunyuan/Hy3 #220](https://github.com/Tencent-Hunyuan/Hy3/pull/220)
- Demo 视频：[92.6 秒完整 Demo（仓库内 MP4 · 1080p）](https://github.com/zmuxuny/hy3-learning-agent/blob/main/assets/demo/learning-agent-hy3-demo.mp4)
- License：MIT

[![观看 Learning Agent · Hy3 92.6 秒完整 Demo](https://raw.githubusercontent.com/zmuxuny/hy3-learning-agent/main/assets/demo/learning-agent-hy3-demo-cover.jpg)](https://github.com/zmuxuny/hy3-learning-agent/blob/main/assets/demo/learning-agent-hy3-demo.mp4)

## 项目是什么

Learning Agent 不是只在用户发消息后调用一次模型的聊天机器人。用户消息、定时心跳和邮件回复都会进入同一套 Agent Runtime；Hy3 在分层上下文中观察当前学习状态，多轮选择原子工具，读取工具结果后继续修正行动，直到完成、需要确认、失败、取消或达到预算。

当前产品只面向一个人在本地电脑或个人服务器上持续运行，不建设账号、团队或多租户平台。

```mermaid
flowchart LR
    U[用户消息] --> R[统一 Agent Runtime]
    H[全局心跳] --> R
    E[邮件回复] --> R
    R --> C[Context Assembler]
    C --> M[Hy3 API]
    M --> T[37 个类型化工具]
    T --> D[(SQLite + Markdown 快照)]
    T --> N[收件箱 / 浏览器 / SMTP]
    R --> S[SSE 可审计运行轨迹]
```

## Hy3 在系统中的角色

Hy3 全程通过腾讯 TokenHub 的 OpenAI-compatible API 调用，不训练、不微调，也不在本地部署模型。它负责：

1. 判断学习目标的信息是否充分，并生成 1–3 个关键澄清问题；
2. 委派受限的规划子 Run，综合课程结构、资源调研和考核建议；
3. 根据工具观察生成可审阅计划提案，而不是直接写死一条后端流程；
4. 读取当前计划版本、任务、证据、复习和记忆，决定用户此刻应该学什么；
5. 选择文件读取、代码执行、提交验收、测验、日历、网页和通知等工具；
6. 在后台心跳触发时自主决定保持安静、提醒、抽查或执行低风险可撤销调整。

System Prompt 定义行为契约，输入/输出 Schema 声明能力，后端 Guard 强制计划作用域、证据门槛、路径、网络、通知频率和用户确认边界。界面只展示面向用户的状态、工具行动和结果，不记录或展示模型私有思维链。

## 已实现的 Harness 能力

- 连续 Session、语义命名、手动改名、消息非破坏式编辑、归档和恢复；
- `SessionPlanLink + handoff_summary`，让全局对话创建计划后显式转入计划 Session；
- `PlanningIntake → 规划子 Run → PlanProposal → 用户采用`，采用前不创建正式计划；
- 具体课程/教程/实验的 `web_search → web_open → resource_save` 两阶段发现与核验；
- `Plan → Stage → Task`、证据门槛、提交验收、测验、XP、复习和可撤销操作；
- 37 个同时具备输入与输出 Schema 的工具，覆盖计划、记忆、网页、文件、Python/Bash、日历和通知；
- Working / Session / Event / Episodic / Plan / Global 分层记忆，长会话压缩、作用域检索、生命周期维护和 Markdown 快照；
- 单实例全局心跳、免打扰、每日上限和冷却 Guard；默认站内收件箱，可选 SMTP 发送与 IMAP 回复回原 Session；
- SSE 运行事件、可折叠工作记录、完整工具轨迹、失败与撤销入口；
- 响应式 Web 工作台，支持桌面、2K 大屏和移动端。

## 两条端到端 Demo

两条流程合并在同一段 92.6 秒视频中，模型决策全部来自 TokenHub Hy3 API；等待时间被剪除，工具调用、计划、证据验收、进度与提醒均来自真实运行状态。

### Demo 1：从模糊目标到正式计划

```text
模糊目标
→ Hy3 判断缺失信息并展示提问卡
→ 规划子 Run 调研课程结构、具体资源与考核
→ 主 Agent 汇总可审阅提案
→ 用户采用后才创建正式 Plan
→ 通过 handoff_summary 在计划 Session 继续
```

这条流程证明 Hy3 会先充分理解需求、搜索并核验真实学习资源，再制定可执行且可追溯的计划。

### Demo 2：知道进度、检查证据并主动跟进

```text
读取真实学习位置
→ 只教学当前任务并给出小练习
→ 读取用户提交文件并运行代码
→ 按任务要求验收，更新进度与 XP
→ 安排复习
→ 心跳读取最新状态并决定提醒或静默
```

这条流程证明 Agent 知道用户在连续计划中的当前位置，核心任务不能无证据打勾，后续复习与主动提醒基于真实状态发生。

## 本地运行

要求 Python 3.11+、Node.js 20+，以及可用的 Hy3 TokenHub Key。

```bash
git clone https://github.com/zmuxuny/hy3-learning-agent.git
cd hy3-learning-agent
./scripts/setup.sh
cp .env.example .env
# 在 .env 中只填写本机 TokenHub Key；邮箱配置可选
./scripts/start.sh
```

打开 <http://127.0.0.1:8000>。自动化验证：

```bash
source .venv/bin/activate
pytest -q
npm --prefix frontend run build
npm --prefix frontend audit --omit=dev
```

## 数据与安全边界

- `.env`、SQLite、运行日志、上下文快照和个人提交文件全部被 Git 忽略；
- 文件工具只能访问 `data/workspace/`，Web 工具逐跳执行 SSRF 校验；
- 代码执行有目录、时间、环境和输出上限，但属于个人可信工作区的有界进程，不冒充容器级安全沙箱；
- 当前规划子 Agent 是只读的受限委员会，不冒充任意任务的通用多 Agent 系统；
- 高风险 Run 暂停—批准—检查点恢复、进程崩溃续跑、费用预算和通用子 Agent 编排属于后续硬化，不在本次 Demo 中伪装为已完成。

完整架构、工具协议、邮箱配置与项目状态均在独立仓库 `docs/` 中维护。
