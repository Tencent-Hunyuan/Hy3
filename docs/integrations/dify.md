# Dify 接入 Hy3

## 工具简介

[Dify](https://github.com/langgenius/dify) 是一个开源 LLMOps 平台，提供工作流、Agent、RAG 与知识库能力。它通过「模型供应商」机制接入 OpenAI 兼容端点，可用 Hy3 作为对话 / 推理 / 工具调用模型。

## 适用场景

- 用可视化工作流编排 Hy3 完成多步任务
- 搭建基于 Hy3 的 Agent / 聊天机器人，并发布为 API 或网页

## 前置条件

- Hy3 端点（推荐 SiliconFlow：`https://api.siliconflow.com/v1`，Model `tencent/Hy3`，以及 API Key）
- 已部署 / 已注册的 Dify

## 配置步骤

### 1. 打开模型供应商

右上角头像 → **设置（Settings）** → **模型供应商（Model Provider）** → 找到 **OpenAI** 并点击「添加 / 设置」。

### 2. 填写连接信息

- **API Key**：你的 Hy3 Key
- **自定义 Base URL（API Base）**：`https://api.siliconflow.com/v1`
- **模型名**：`tencent/Hy3`（在模型列表中添加）

### 3. 在应用中使用

新建「聊天助手 / 工作流 / Agent」应用，模型选择 `tencent/Hy3` 即可。若用 Agent 节点，可开启工具调用以发挥 Hy3 的 `hy_v3` function calling 能力。

## 配置参数表

| 字段 | 值 |
| --- | --- |
| 供应商 | OpenAI（兼容） |
| API Base / Base URL | `https://api.siliconflow.com/v1` |
| API Key | 你的 Hy3 Key |
| 模型名 | `tencent/Hy3` |

## 验证对话

```
你（在工作流里）：把「今天天气不错，我们去下棋」翻译成英文。
Hy3：The weather is nice today; let's go play Go (or Chinese chess / Gomoku).
```

## 配置示意图

![Dify 配置示意](./assets/dify.svg)

## 提示

- Dify 工作流中把 Hy3 用作 Agent 节点时，复杂任务建议开启深度思考（`reasoning_effort: high`，若网关支持）。
- 自建 vLLM 网关时，Base URL 填 `http://<host>:8000/v1`，模型名 `hy3`。
