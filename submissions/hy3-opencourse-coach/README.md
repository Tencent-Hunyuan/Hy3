# Hy3 OpenCourse Coach

> 从 MIT 6.0001 / 6.006 编程练习，到“提交 → 隔离执行 → Hy3 评估 → 改进答案 → 错题本”的完整学习闭环。

- 独立应用仓库：https://github.com/hachimiOfficial/hy3-opencourse-coach
- 对应任务：[Issue #4 · Build a vibe-coded application powered by Hy3](https://github.com/Tencent-Hunyuan/Hy3/issues/4)
- 演示视频（1 分 45 秒）：https://github.com/hachimiOfficial/hy3-opencourse-coach/blob/main/docs/demo/hy3-opencourse-coach-demo.mp4
- 验证证据：[release-checklist.md](https://github.com/hachimiOfficial/hy3-opencourse-coach/blob/main/docs/validation/release-checklist.md)
- 本地运行：`uv sync --all-groups --frozen && uv run uvicorn app.main:app --host 127.0.0.1 --port 8000`，浏览器打开 `http://localhost:8000`

## 项目说明

Hy3 OpenCourse Coach 是一款受控本地运行的编程练习 Web 应用，面向经审核的 MIT 6.0001 Fall 2016 与
MIT 6.006 Spring 2020 练习题。学习者按课程、主题、难度筛选题目并提交代码或书面推理；代码在一次性
Docker Runner（无网络、非 root、只读根文件系统）中执行并产出不可变的执行证据；Hy3 基于该证据生成
分维度评估、改进答案与强化练习题，符合条件的错题沉淀到错题本。

## Hy3 在系统中的角色

Hy3 是本项目唯一的生成式模型，负责答案评估、改进答案、强化练习与导入预审的生成，全程通过
OpenAI Chat Completions 兼容的 Hy3 API 调用，且所有大模型访问统一收敛在 Provider 无关的
`LlmClient` 边界之后：

- 不做训练、微调或本地模型推理；
- API Key 与 base URL 只保留在服务端环境变量，不进入仓库、日志、快照或浏览器响应；
- 每个 InferenceJob 快照 Provider 配置并做漂移比对，配置不一致时不调用模型，系统无任何自动回退；
- 生成内容必须通过 Docker Runner 校验后才对学习者展示。

## 两个端到端 Demo

1. **边界用例诊断流程**：筛选题目 → 提交带缺陷的代码 → Docker 隔离执行出证据 → Hy3 评估定位
   material weakness → 生成改进答案与强化题 → 错题本沉淀并重新练习。
2. **复杂度改进流程**：提交低效实现 → 执行证据 → Hy3 评估复杂度弱点 → 生成优化答案 →
   Docker 校验后展示 → 强化练习闭环。

两条流程均以真实 Hy3 在移动端与桌面端跑通（`tests/e2e/test_boundary_case_diagnosis.py` 与
`tests/e2e/test_complexity_improvement.py`，`RUN_REAL_HY3_TESTS=1` 显式触发，4 passed，
2026-07-31 验收）。

## 安全与可复现

- Docker Runner：一次性镜像、非 root、禁网、只读根文件系统，CPU/内存/PID/墙钟/tmpfs 受限，无主机回退；
- 确定性门禁：任务清单 206/206；Ruff、mypy、确定性测试与 85% 覆盖率门槛通过；CI 使用 FakeLlmClient，
  真实 Hy3 检查必须显式触发；
- 秘密只在服务端；`.env` 不入库；不记录 learner 数据、提示词或模型响应；
- 以本地可运行 Web 应用交付，MIT 开源，README 与 `docs/validation/` 证据齐全。

## AI 编程协作

架构、实现、测试与验证由 Codex 协作完成（Spec Kit 规格驱动 + 严格 TDD），协作产物与验收证据记录在
仓库 `docs/` 与 `specs/` 目录。
