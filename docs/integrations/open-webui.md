# Open WebUI 接入 Hy3

## 工具简介

[Open WebUI](https://github.com/open-webui/open-webui) 是一个自托管、可本地运行的 ChatGPT 风格聊天界面，支持 OpenAI 兼容 API、多模型切换、RAG 与插件。把 Hy3 接进去，就能拥有一个带 Web 界面的 Hy3 聊天助手。

## 适用场景

- 个人 / 团队搭一个带网页界面的 Hy3 聊天入口
- 需要多会话、历史记录、模型切换的管理界面

## 前置条件

- 一个可用的 Hy3 端点（推荐 SiliconFlow：`https://api.siliconflow.com/v1`，Model `tencent/Hy3`，以及你的 API Key）
- 已部署的 Open WebUI（Docker 或 `pip install open-webui`）

## 配置步骤

### 1. 打开模型设置

登录 Open WebUI → 左下角头像 → **设置（Settings）** → **管理员设置（Admin Settings）** → **模型（Models）**。

### 2. 连接一个 OpenAI 兼容 API

在模型页选择 **OpenAI** 提供方（或「连接一个 OpenAI 兼容的 API」），填写以下信息：

- **API Base URL**：`https://api.siliconflow.com/v1`
- **API Key**：你的 Hy3 Key
- **模型 ID**：`tencent/Hy3`（点击「+」添加）

### 3. 保存并验证

点击保存，返回主界面新建会话，在模型下拉中选择 `tencent/Hy3`，发送一条消息测试。

## 配置参数表

| 字段 | 值 |
| --- | --- |
| 提供方 | OpenAI（兼容） |
| Base URL | `https://api.siliconflow.com/v1` |
| API Key | 你的 Hy3 Key |
| Model ID | `tencent/Hy3` |

## 验证对话

```
你：用一句话介绍你自己。
Hy3：我是腾讯混元开源的 Hy3，一个 295B 参数的 MoE 模型，擅长推理、编码与长文本处理。
```

## 配置示意图

![Open WebUI 配置示意](./assets/open-webui.svg)

## 提示

- 如需深度思考，可在请求里让网关侧 / 代理侧开启 `reasoning_effort: high`；Open WebUI 默认透传参数。
- 想接 Novita，只需把 Base URL 换成 `https://api.novita.ai/openai`、Model 换成 `tencent/hy3`。
