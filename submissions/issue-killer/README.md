# Issue-killer

> 从一个 GitHub Issue，到一份有证据、能验证、可以直接开工的贡献计划。

- 独立应用仓库：https://github.com/user-A100/issue-killer-hy3
- 对应任务：[Issue #4 · Build a vibe-coded application powered by Hy3](https://github.com/Tencent-Hunyuan/Hy3/issues/4)
- 项目封面：https://github.com/user-A100/issue-killer-hy3/blob/main/public/og.png
- 演示 GIF（18 秒）：https://github.com/user-A100/issue-killer-hy3/blob/main/docs/demo/issue-killer-demo.gif
- 评测报告：https://github.com/user-A100/issue-killer-hy3/blob/main/evals/report.md
- CodeBuddy 复核：https://github.com/user-A100/issue-killer-hy3/blob/main/docs/codebuddy-review.json
- 本地运行：`npm install && npm run dev`，打开 `http://localhost:3000`

![Issue-killer 项目封面](https://raw.githubusercontent.com/user-A100/issue-killer-hy3/main/public/og.png)

![Issue-killer 双流程演示](https://raw.githubusercontent.com/user-A100/issue-killer-hy3/main/docs/demo/issue-killer-demo.gif)

## 项目说明

Issue-killer 是一个面向开源贡献者的 Web 工作台。用户输入公开 GitHub Issue 或 Pull Request 地址，应用先通过 GitHub REST API 读取 Issue、仓库元信息、README、CONTRIBUTING 和真实根目录，再让 Hy3 生成结构化的任务摘要、验收标准、代码入口、实施步骤、风险、待确认问题与测试计划。

## Hy3 的角色

Hy3 是本项目唯一的生成式模型，负责把经过白名单校验的 GitHub 证据转换为可执行的贡献计划。项目全程通过兼容 OpenAI Chat Completions 协议的 Hy3 API 调用：

```text
POST https://tokenhub-intl.tencentcloudmaas.com/v1/chat/completions
model: hy3
```

项目不进行训练、微调或本地模型推理。Hy3 不直接联网、不访问任意 URL，也不执行代码。

## 两个端到端 Demo

1. **产品型任务**：`Tencent-Hunyuan/Hy3 #4`
   - 识别 API、交互前端、双流程、两分钟内演示、开源和文档等要求。
2. **工程型任务**：`Tencent/VulnGym #5`
   - 识别整数/区间行号、跨文件调用链、保守/修复模式、修改日志与 JSONL 约束。

两个流程均真实经过 GitHub 证据抓取 → Hy3 API → JSON 校验 → Web 报告，结果为 **2 PASS / 0 FAIL**。

## 安全与可复现

- 只接受 `github.com` 的 HTTPS Issue/PR 地址，并从解析后的 owner/repo/number 构造固定 API 路径。
- API Key 只用于当前请求，不写入浏览器存储、日志、数据库或评测产物。
- 模型推荐的代码入口只能来自 GitHub API 返回的真实根目录路径。
- CodeBuddy CLI 已完成真实安全复核，最终结论为 `pass`，无 high/medium 问题。
- 提供 `npm run lint`、`npm test` 和 `npm run eval`，当前结果为 7/7 测试与 2/2 真实 Hy3 流程通过。
- 以本地可运行 Web 应用交付，不依赖第三方公开托管地址。
- MIT 开源，README、架构、安全边界、Demo 指南和 AI 协作记录齐全。

## AI 编程协作

模块级协作内容、人工决策、验证方式与 CodeBuddy 最终复核记录在：

https://github.com/user-A100/issue-killer-hy3/blob/main/docs/AI_COLLABORATION.md
