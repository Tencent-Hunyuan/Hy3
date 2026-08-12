# LobeChat 接入 Hy3

## 工具简介

[LobeChat](https://github.com/lobehub/lobe-chat) 是一个开源、现代化的聊天前端，支持多模型、多模态与 Web / 桌面端。它通过「模型提供方」机制接入 OpenAI 兼容端点，适合把 Hy3 当成一个可切换的聊天模型来用。

## 适用场景

- 想要一个好看、可多模型对比的聊天客户端
- 桌面 / 网页端随时调用 Hy3

## 前置条件

- Hy3 端点（推荐 SiliconFlow：`https://api.siliconflow.com/v1`，Model `tencent/Hy3`，以及 API Key）
- 已打开的 LobeChat（[web](https://lobechat.com) 或桌面版）

## 配置步骤

### 1. 打开模型提供方

点击左下角 **设置（⚙）** → **模型提供方（Model Provider）** → 找到并点击 **OpenAI**。

### 2. 启用并填写

- 开启 **启用（Enable）** 该提供方
- **API Key**：你的 Hy3 Key
- 开启 **自定义端点（Custom Endpoint / 自定义 API 地址）**，填写：
  - **自定义 API 地址**：`https://api.siliconflow.com/v1`

### 3. 添加自定义模型

在模型列表里新增一个模型：

- **模型名 / ID**：`tencent/Hy3`
- **类型**：对话（Chat）

### 4. 验证

新建会话，模型选择 `tencent/Hy3`，发送消息测试。

## 配置参数表

| 字段 | 值 |
| --- | --- |
| 提供方 | OpenAI |
| 自定义 API 地址 | `https://api.siliconflow.com/v1` |
| API Key | 你的 Hy3 Key |
| 模型 ID | `tencent/Hy3` |

## 验证对话

```
你：帮我写一段欢迎语，用于五子棋游戏开场。
Hy3：欢迎来到黑白对弈之境，落子有声，方圆之间见真章。
```

## 配置示意图

![LobeChat 配置示意](./assets/lobechat.svg)

## 提示

- LobeChat 填 Base URL 时要**带上 `/v1`**，否则会 404。
- 多模型切换：可同时添加 `tencent/Hy3` 与本地模型，方便横向对比。
