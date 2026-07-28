# Changelog

本项目遵循 [Keep a Changelog](https://keepachangelog.com/) 约定，版本号采用 [语义化版本](https://semver.org/lang/zh-CN/)。

## [Unreleased]

### 新增
- 基于混元（Hy3）大模型的命令行编程助手：事件驱动主循环 + 工具增强架构。
- 交互式 CLI（`agent/cli.py`）：支持 `/plan`、`/stream` 等命令。
- 工具集：`file_read` / `write_file` / `patch_file` / `shell` / `search_code` / `fs_list` / `fs_glob` / `ask_user` / `todo_*` / 可选 `rag`。
- 引擎能力：双层记忆、上下文 token 预算管理、会话持久化、工具重复守卫、工作区边界守卫、Plan Mode、Skills 技能系统。
- 多 Provider 支持：`openai`（默认，含 Hy3 等 OpenAI 兼容端点）与 `anthropic`。
- 真实数据驱动测试：152 项 pytest + 17 个确定性 Benchmark 任务（含 4 个消融实验）。
- 端到端演示：`live_smoke.py`（只读）与 `demos/demo_write.py`（写操作），配套 GIF。
- 开源脚手架：MIT LICENSE、Dockerfile、Makefile、GitHub Actions CI。

### 修复（真实 bug）
- `openai_provider.chat_stream` 增量 `tool_calls` chunk 缺 `id` 字段的 `AttributeError`。
- `shell.py` / `search.py` 直接绑定旧 `WORKSPACE` 致越界执行。
- `search_code` 缺失 workspace 边界检查。
- `AgentEngine._approver` 在 `approve=True/False` 时未归一化为可调用，致写工具崩溃。
