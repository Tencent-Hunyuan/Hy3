# OpenRouter 接入 Hy3

## 工具简介

[OpenRouter](https://openrouter.ai) 是一个聚合 API 平台，一个 API Key 就能调用多家厂商托管的模型。腾讯 Hy3 已在 OpenRouter 上架，模型 ID 为 `tencent/hy3`，由 GMICloud、Baidu Qianfan、Tencent Cloud、DeepInfra、NovitaAI、AtlasCloud 等多家 provider 共同托管，平台会自动路由到可用节点。

## 适用场景

- 不想分别注册多家厂商，用一个 OpenRouter Key 统一调用 Hy3
- 需要跨模型切换（Hy3 / 其他模型共用一个接入层）
- 快速验证 Hy3 的推理、工具调用、长上下文能力

## 安装与版本要求

OpenRouter 是纯 API 平台，**无需本地安装**。任选一种调用方式：

- **OpenAI SDK**（Python / Node.js，把 `base_url` 指向 OpenRouter 即可）
- **OpenRouter 官方 SDK**（`@openrouter/sdk`）
- 直接 `curl` HTTP 调用

## 配置项

| 配置项 | 值 |
| --- | --- |
| Base URL | `https://openrouter.ai/api/v1` |
| Model | `tencent/hy3` |
| 鉴权 | `Authorization: Bearer <OPENROUTER_KEY>` |
| 协议 | OpenAI Chat Completions（也支持 Responses API） |

**API Key**：登录 OpenRouter → [Keys](https://openrouter.ai/workspaces/default/keys) 页创建。

## 配置步骤

### 1. 创建 API Key

访问 [openrouter.ai/keys](https://openrouter.ai/workspaces/default/keys) → **Create Key** → 复制生成的 `sk-or-...`。

### 2. 用 OpenAI SDK 调用

Python：

```python
from openai import OpenAI

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key="sk-or-xxx",
)

resp = client.chat.completions.create(
    model="tencent/hy3",
    messages=[{"role": "user", "content": "用一句话介绍五子棋的必胜策略"}],
)
print(resp.choices[0].message.content)
```

curl：

```bash
curl https://openrouter.ai/api/v1/chat/completions \
  -H "Authorization: Bearer $OPENROUTER_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"tencent/hy3","messages":[{"role":"user","content":"你好"}]}'
```

### 3. 验证

发送一条简单消息，收到回复即接入成功。

## 配置示意图

![OpenRouter 配置示意](./assets/openrouter.png)

## 端到端 demo

在 OpenRouter 上跑一个「推理 + 工具调用」的完整任务：让 Hy3 判断当前天气情况并决定是否提醒带伞（展示 function calling）。

```python
tools = [{
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "查询指定城市天气",
        "parameters": {
            "type": "object",
            "properties": {"city": {"type": "string"}},
            "required": ["city"],
        },
    },
}]

resp = client.chat.completions.create(
    model="tencent/hy3",
    messages=[{"role": "user", "content": "武汉今天会下雨吗？需要带伞吗？"}],
    tools=tools,
)
print(resp.choices[0].message.tool_calls)
```

Hy3 会返回一个 `get_weather` 的工具调用请求，`city` 参数为「武汉」，验证了它的工具调用能力。

## 常见注意事项

- **Model ID 大小写**：必须写小写 `tencent/hy3`，写成 `tencent/Hy3` 会 404。
- **免费窗口已结束**：`tencent/hy3:free` 的限时免费已于 2026-07-21 到期，现在为付费（约 $0.14 / $0.58 每百万 token，以 OpenRouter 页面实时价格为准）。
- **鉴权头**：OpenRouter 要求 `Authorization: Bearer`，可选附加 `HTTP-Referer` 和 `X-Title`（用于平台统计，不影响调用）。
- **路由模式**：默认 Balanced 按「价格+速度」路由；追求最高工具调用准确率可选 Exacto 模式。
- **上下文**：256K（262K），长文档任务可直接传入。
