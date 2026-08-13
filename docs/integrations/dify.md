# Dify 接入 Hy3

## 工具简介

[Dify](https://github.com/langgenius/dify) 是一个开源 LLMOps 平台，提供工作流、Agent、RAG 与知识库能力。它通过「模型供应商」机制接入 OpenAI 兼容端点，可用 Hy3 作为对话 / 推理 / 工具调用模型。

## 适用场景

- 用可视化工作流编排 Hy3 完成多步任务
- 搭建基于 Hy3 的 Agent / 聊天机器人，并发布为 API 或网页

## 安装与版本要求

- Dify 云端版（cloud.dify.ai）或自托管版（Docker Compose 部署，需 Docker 20.10+）
- 自托管：`git clone https://github.com/langgenius/dify && cd dify/docker && docker compose up -d`
- Hy3 端点（推荐 腾讯云 TokenHub：`https://tokenhub.tencentmaas.com/v1`，Model `hy3`，以及 API Key）

## 配置步骤

### 1. 打开模型供应商

右上角头像 → **设置（Settings）** → **模型供应商（Model Provider）** → 找到 **OpenAI** 并点击「添加 / 设置」。

### 2. 填写连接信息

- **API Key**：你的 Hy3 Key
- **自定义 Base URL（API Base）**：`https://tokenhub.tencentmaas.com/v1`
- **模型名**：`hy3`（在模型列表中添加）

### 3. 在应用中使用

新建「聊天助手 / 工作流 / Agent」应用，模型选择 `hy3` 即可。若用 Agent 节点，可开启工具调用以发挥 Hy3 的 function calling 能力。

## 配置参数表

| 字段 | 值 |
| --- | --- |
| 供应商 | OpenAI（兼容） |
| API Base / Base URL | `https://tokenhub.tencentmaas.com/v1` |
| API Key | 你的 Hy3 Key |
| 模型名 | `hy3` |

## 对话示例（示意）

```
你（在工作流里）：把「今天天气不错，我们去下棋」翻译成英文。
Hy3：The weather is nice today; let's go play Go (or Chinese chess / Gomoku).
```

## 配置示意图

![Dify 配置示意](./assets/dify.png)

## 常见注意事项

- **模型名要手动添加**：Dify 不会自动列出 `hy3`，需在模型供应商里手动新增模型名并保存。
- **Base URL 与 Key**：走 腾讯云 TokenHub 填 `https://tokenhub.tencentmaas.com/v1`；自建 vLLM 网关填 `http://<host>:8000/v1`，模型名 `hy3`。
- **Agent 节点用工具调用**：Dify 的 Agent 节点把 Hy3 用作推理模型时，复杂任务建议开启深度思考（`reasoning_effort: high`，若网关支持），并确认 function calling 可用。
- **工作流调试**：连接失败优先查 Key 是否完整、Base URL 是否多斜杠、模型名是否与平台一致。
