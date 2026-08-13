# Cline 接入 Hy3

## 工具简介

[Cline](https://github.com/cline/cline) 是 VS Code 中的 AI 编码 Agent 插件，能读文件、执行命令、调用工具。它原生支持「OpenAI Compatible」提供方，可直接接 Hy3 做代码生成与编辑。

## 适用场景

- 在 VS Code 里用 Hy3 做编码、重构、Bug 修复
- 利用 Hy3 的工具调用能力让 Cline 自主完成多步开发任务

## 安装与版本要求

- VS Code（建议 1.90+）或兼容的 VS Code 系编辑器（如 Cursor / Windsurf）
- 在扩展市场搜索 **Cline** 安装，建议保持最新版（其 OpenAI Compatible 提供方在较新版本才稳定）
- Hy3 端点（推荐 腾讯云 TokenHub：`https://tokenhub.tencentmaas.com/v1`，Model `hy3`，以及 API Key）

## 配置步骤

### 1. 打开 API 设置

打开 Cline 面板 → 点击齿轮（设置）→ **API Provider** 下拉选择 **OpenAI Compatible**。

### 2. 填写端点

- **Base URL**：`https://tokenhub.tencentmaas.com/v1`
- **API Key**：你的 Hy3 Key
- **Model ID**：`hy3`

### 3. 保存并验证

点击保存，发送「帮我写一个快速排序」测试代码生成。

## 配置参数表

| 字段 | 值 |
| --- | --- |
| API Provider | OpenAI Compatible |
| Base URL | `https://tokenhub.tencentmaas.com/v1` |
| API Key | 你的 Hy3 Key |
| Model ID | `hy3` |

## 对话示例（示意）

```
你：用 Python 写一个二分查找函数。
Hy3（Cline）：生成代码并在编辑器中写入文件……
```

## 配置示意图

![Cline 配置示意](./assets/cline.png)

## 常见注意事项

- **Model ID 大小写**：腾讯云 TokenHub 是 `hy3`，Novita 是 `tencent/hy3`，按所用平台填，写错会报 404。
- **Base URL 不带末尾斜杠**：填 `https://tokenhub.tencentmaas.com/v1`，不要写成 `/v1/`。
- **工具调用**：Cline 的 Agent 模式依赖 function calling，Hy3 原生支持（自建 vLLM 加 `--tool-call-parser hy_v3`，SGLang 用 `hunyuan`），可正常完成多步编码任务。
- **复杂任务**：整仓库重构等任务建议配合 `reasoning_effort: high`，让 Hy3 先深度思考再动手。
- **上下文限制**：Hy3 为 256K，超大代码库超限时让 Cline 截断/总结后再传。
