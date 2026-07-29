# Hy3 AI 编程工具接入实测

本目录记录 5 个 AI 编程工具接入 Hy3 的真实验证。所有工具使用同一个
[Duration CLI 测试基线](fixture/duration-cli/README.md)，每次都从失败状态开始：

- 初始测试：2 passed / 2 failed；
- 目标：支持 `1h30m` 等复合时长；
- 禁止修改测试或增加依赖；
- 最终验收：4 passed / 0 failed、`node src/cli.js 1h30m` 输出 `5400`；
- 额外隐藏检查：`1h 30m` 必须被拒绝。

## 统一接入参数

| 项目 | 值 |
| --- | --- |
| 实测日期 | 2026-07-29 |
| Base URL | `https://tokenhub-intl.tencentcloudmaas.com/v1` |
| 完整接口 | `https://tokenhub-intl.tencentcloudmaas.com/v1/chat/completions` |
| 模型名 | `hy3` |
| 鉴权 | `Authorization: Bearer $HY3_API_KEY` |
| 协议 | OpenAI-compatible Chat Completions |
| Key 区域 | TokenHub 国际端点；与其他区域的 Key 不混用 |

## 验证矩阵

| 工具 | 实测版本 | 最小对话 | 修改代码 | 自行运行测试 | 最终公开测试 | 隐藏检查 |
| --- | --- | --- | --- | --- | --- | --- |
| [CodeBuddy Code](codebuddy.md) | 2.128.1 | 通过 | 通过 | 通过 | 4/4 | 通过 |
| [Aider](aider.md) | 0.86.2 | 通过 | 通过 | 通过 | 4/4 | 通过 |
| [OpenCode](opencode.md) | 1.18.9 | 通过 | 通过 | 通过 | 4/4 | 通过 |
| [Continue CLI](continue.md) | 1.5.47 | 通过 | 通过 | 通过 | 4/4 | 二次修正后通过 |
| [Cline CLI](cline.md) | 3.0.47 | 通过 | 通过 | 通过 | 4/4 | 通过 |

机器可读的同一份结果见 [validation-matrix.json](validation-matrix.json)。

## 如何看待这些结果

“API 能回复你好”只证明鉴权和基础协议可用，不能证明编程代理可用。因此每份指南都同时记录：

1. 一个固定的最小回复；
2. 一次真实文件修改；
3. 测试执行；
4. 独立于模型自报结果的外部验收；
5. 工具在 Windows 上暴露出的真实限制。

这些结果只对表中版本、实测日期和当前 TokenHub 端点负责。未测试的图片输入、超长上下文和更复杂
的并行工具调用，不写成已支持。

## 配套小作品

[Hy3 Relay｜上下文接力站](https://github.com/user-A100/hy3-relay) 将已有代码、日志和对话
整理为经过脱敏、结构校验与证据检查的跨工具接力包，并生成适配目标 AI 编程工具的提示词。
仓库包含源码、25 项自动测试、README 和 57.7 秒演示视频。
