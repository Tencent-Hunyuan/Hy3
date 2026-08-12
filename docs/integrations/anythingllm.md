# AnythingLLM 接入 Hy3

## 工具简介

[AnythingLLM](https://github.com/Mintplex-Labs/anything-llm) 是一个全栈文档 RAG 平台（桌面 / 自托管），可以把 PDF、Word、网页等文档喂给大模型做问答。它内置「Generic OpenAI」提供方，可直接接入 Hy3。

## 适用场景

- 把论文 / 技术手册 / 法规文档接入 Hy3 做中文问答
- 本地知识库 + Hy3 长上下文（256K）处理长文档

## 前置条件

- Hy3 端点（推荐 SiliconFlow：`https://api.siliconflow.com/v1`，Model `tencent/Hy3`，以及 API Key）
- 已安装的 AnythingLLM（桌面版或 Docker）

## 配置步骤

### 1. 打开 AI 提供商设置

左下角 **⚙ 设置** → **AI 提供商（AI Providers）** → 选择 **Generic OpenAI**。

### 2. 填写连接信息

- **Base URL**：`https://api.siliconflow.com/v1`
- **API Key**：你的 Hy3 Key
- **Chat Model**：`tencent/Hy3`
- **Token Context Window**（可选）：`256000`

### 3. 保存并验证

点击保存，新建 Workspace，上传一份文档，用中文提问测试 RAG 效果。

## 配置参数表

| 字段 | 值 |
| --- | --- |
| 提供方 | Generic OpenAI |
| Base URL | `https://api.siliconflow.com/v1` |
| API Key | 你的 Hy3 Key |
| Chat Model | `tencent/Hy3` |
| Context Window | `256000`（可选） |

## 验证对话

```
你：根据上传的论文，Hy3 在 SWE-Bench 上的表现如何？
Hy3：根据文档，Hy3 在不同 agent 脚手架（CodeBuddy/Cline/KiloCode）上的准确率方差控制在 4% 以内……
```

## 配置示意图

![AnythingLLM 配置示意](./assets/anythingllm.svg)

## 提示

- AnythingLLM 的「Generic OpenAI」是接入任意 OpenAI 兼容模型最稳的路径。
- 长文档问答可结合 Hy3 的 256K 上下文，减少分块丢失。
