# Cursor 接入 Hy3

## 工具简介

[Cursor](https://cursor.com) 是基于 VS Code 的 AI IDE，内置代码补全、对话、Agent 等功能。它支持接入任意 OpenAI 兼容的自定义模型，因此可以把 Hy3 作为底层模型用于编码、重构与多步开发任务。

## 适用场景

- 在 Cursor 里用 Hy3 做代码生成、Bug 修复、代码审查
- 让 Hy3 的 Agent 能力驱动 Cursor 的自主开发流程
- 已有 Hy3 的 API Key（腾讯云 TokenHub / Novita 等），想在 Cursor 里复用

## 安装与版本要求

- Cursor 桌面版（macOS / Windows / Linux），从 [cursor.com](https://cursor.com) 下载安装
- 较新版本支持自定义 OpenAI 兼容模型；建议更新到最新版
- 一个 Hy3 端点（推荐 腾讯云 TokenHub：`https://tokenhub.tencentmaas.com/v1`，Model `hy3`，以及 API Key）

## 配置项

| 配置项 | 值 |
| --- | --- |
| 提供方 | OpenAI（兼容自定义端点） |
| Base URL | `https://tokenhub.tencentmaas.com/v1` |
| API Key | 你的 Hy3 Key（`sk-...`） |
| Model | `hy3` |
| 协议 | OpenAI Chat Completions |

## 配置步骤

### 1. 打开模型设置

Cursor 中 `Ctrl/Cmd + Shift + J`（或右上角齿轮 → **Settings**）→ 找到 **Models**。

### 2. 添加自定义模型

在 Models 页的 OpenAI / 自定义模型区域，选择「OpenAI API」或「Add model」，填写：

- **Base URL / API Base**：`https://tokenhub.tencentmaas.com/v1`
- **API Key**：你的 Hy3 Key
- **Model name**：`hy3`（必须与 腾讯云 TokenHub 的模型名严格一致，大小写敏感）

> 不同版本的入口文案略有差异（有的叫「OpenAI API Key + Base URL」，有的叫「Custom Model」），本质都是填这三项。

### 3. 验证

保存后在模型下拉中选中 `hy3`，打开 Chat 问「帮我写一个 Python 快速排序」，能正常生成即成功。

## 配置示意图

![Cursor 配置示意](./assets/cursor.png)

## 端到端 demo

在 Cursor 里用 Hy3 完成一个真实编码任务：

1. 打开一个项目，选中某个函数
2. 用 `Ctrl/Cmd + K` 或 Chat 输入：「给这个函数补充类型注解，并写单元测试」
3. Hy3 会读取上下文，生成带类型注解的版本和测试代码

这一步同时验证了 Hy3 的代码理解与长上下文能力（大文件也能完整读入）。

## 常见注意事项

- **Model 名大小写**：腾讯云 TokenHub 上是 `hy3`，Novita 上是 `tencent/hy3`，按你用的平台填，写错会 404。
- **Base URL 别带末尾斜杠**：填 `https://tokenhub.tencentmaas.com/v1`，不要写成 `/v1/`。
- **工具调用**：Cursor 的 Agent 模式会频繁调用 function calling，Hy3 原生支持；若走自建 vLLM，需在服务端加 `--tool-call-parser hy_v3`。
- **复杂重构**：多文件大改动建议开启深度思考（`reasoning_effort: high`），让 Hy3 先规划再动手。
- **Key 安全**：Key 只保存在 Cursor 本地配置，不要提交到项目仓库。
