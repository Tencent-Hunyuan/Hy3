【犀牛鸟实战issue】Build an MCP Server powered by Hy3
【问题描述】
基于 MCP（Model Context Protocol）协议，开发一个可被主流 AI 客户端（如 CodeBuddy / WorkBuddy / Cursor / Cline 等）即插即用的 MCP Server，内部调用 Hy3 API 完成特定场景下的任务。

【期望改进】
产出一个开源的、可一键安装的 MCP Server 包，让任何支持 MCP 的客户端无需额外开发即可接入 Hy3 的能力。

【完成方式】
请基于活动专用分支 rhinobird2026 开发，并向该分支提交 Pull Request。

目标分支为 rhinobird2026：https://github.com/Tencent-Hunyuan/Hy3/tree/rhinobird2026

参与者自选一个应用场景（也可自拟），将 Hy3 的能力封装为若干 MCP tool：

深度研究助手（搜索 + Hy3 分析 + 结论生成）

代码评审（读取 diff + Hy3 审阅 + 意见输出）

知识库问答（文件解析 + Hy3 问答）

数据分析（读取 CSV/JSON + Hy3 分析 + 图表描述）

自拟其他方向

要求：

使用 MCP Python SDK 或 TypeScript SDK 实现，遵循 MCP 协议规范。

Server 至少暴露 3 个 tool，每个 tool 包含清晰的名称、参数描述和功能说明。

Server 内部调用 Hy3 API 完成核心推理，可额外接入 1~2 个数据源或外部工具（搜索 API / 本地文件读取 / 数据库查询等）。

采用本地 stdio 模式运行即可，不要求公网部署；代码中不得硬编码任何 API Key，须通过环境变量传入。

在至少 2 个不同的 MCP 客户端中验证可用（例如 CodeBuddy / WorkBuddy + Cursor，或 Cline + Open WebUI 等）。其中 CodeBuddy / WorkBuddy 需提供项目级 MCP 配置示例或 CLI 添加命令，包含 MCP Server 启动命令、必要环境变量和至少一个可运行的工具调用 demo。

打包为可一键安装的形式（不要求发布到 npm / PyPI 公共仓库），附完整 README（含安装方式、配置说明、使用示例）。

录制 demo 视频或 GIF，展示在 MCP 客户端中实际调用 Server 完成任务的过程。

备注
本issue为2026犀牛鸟开源人才培养活动专属issue，仅供已报名参与犀牛鸟活动的同学认领。

【认领时间】
7月1日～7月31日（7月1日前认领视为无效❗）

【认领方式】
在本issue评论区回复“已认领本任务”，即视为认领成功。

【活动报名】
需提前完成犀牛鸟报名问卷，问卷将用于活动登记和奖励发放：https://wj.qq.com/s2/26888567/gh2q
