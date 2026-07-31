
# Hy3 工具接入指南

本目录整理 Hy3 在 6 个常见开发工具中的接入流程。每篇文档都包含安装准备、模型配置、首次调用、任务验证和排错记录。

## 通用接口信息

Hy3 可通过腾讯云 TokenHub 以 OpenAI 兼容方式调用：

| 配置项 | 值 |
| --- | --- |
| Base URL | `https://tokenhub.tencentmaas.com/v1` |
| Model | `hy3` |
| API Key | 腾讯云 TokenHub 控制台创建的密钥 |
| Chat API | `/chat/completions` |

如果通过 OpenRouter 使用 Hy3，模型名通常配置为：

```text
tencent/hy3
```

> 不要把 API Key 写进仓库、截图或录屏。推荐统一放在环境变量中。

## 已覆盖工具

| 工具 | 指南 | 适合场景 |
| --- | --- | --- |
| OpenRouter | [openrouter.md](./openrouter.md) | 快速体验、统一路由、多模型对比 |
| Codex CLI | [codex-cli.md](./codex-cli.md) | 命令行编程、代码仓库协作 |
| Cline | [cline.md](./cline.md) | VS Code 内的 Agent 编程 |
| Continue | [continue.md](./continue.md) | VS Code/JetBrains 内补全与对话 |
| Aider | [aider.md](./aider.md) | 终端内自动修改代码 |
| Dify | [dify.md](./dify.md) | 低代码 Agent 和工作流应用 |

## 统一验证任务

每个工具使用同一个小任务，便于横向对比配置效果：

```text
请用 Python 写一个函数，输入若干任务及预计耗时，输出按优先级排序后的今日计划，并给出 3 条解释。
```

配套演示 GIF：

![Hy3 六工具接入演示](./assets/hy3-six-tools-demo.gif)

GIF 覆盖 OpenRouter、Codex CLI、Cline、Continue、Aider 和 Dify 的配置、首次调用和统一任务验证过程。截图或录屏中不展示真实 API Key。

如果继续补充单工具截图，建议包含：

- 配置页：Base URL、模型名、API Key 输入框，Key 需要打码。
- 首次调用：Hy3 正常返回结果。
- 任务验证：能看到代码、文件修改、工作流输出或应用结果。

## 配套示例

配套仓库 `hy3-showcase-demo` 提供一个项目计划生成器：输入项目目标后，Hy3 返回里程碑、风险和下一步行动。README 中需要放置运行说明、演示视频或 GIF，并说明如何配置 `TOKENHUB_API_KEY`。
