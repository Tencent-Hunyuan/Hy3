# Hy3 API Quickstart

5 分钟跑通第一次调用，半小时上手主要能力。

---

## 目录

- [1. 基础信息](#1-基础信息)
- [2. 获取 API Key](#2-获取-api-key)
- [3. 最小可运行示例](#3-最小可运行示例)
- [4. 核心参数说明](#4-核心参数说明)
- [5. 思考模式（Reasoning Mode）](#5-思考模式reasoning-mode)
- [6. 工具调用（Tool Calling）](#6-工具调用tool-calling)
- [7. 流式输出（Streaming）](#7-流式输出streaming)
- [8. 常见报错排查](#8-常见报错排查)
- [9. 最佳实践](#9-最佳实践)
- [10. 下一步](#10-下一步)

---

## 1. 基础信息

| 项目 | 说明 |
|:---|:---|
| **Base URL** | `https://tokenhub.tencentmaas.com/v1` |
| **API 协议** | OpenAI 兼容（`/v1/chat/completions`、`/v1/models` 等） |
| **API Key** | 从腾讯混元平台获取，格式为 `sk-...`（见[第 2 节](#2-获取-api-key)） |
| **模型名** | `hy3` |
| **最大上下文** | 256K tokens |
| **推荐参数** | `temperature=0.9`，`top_p=1.0` |

---

## 2. 获取 API Key

### 2.1 申请 Key

通过腾讯混元平台申请 API Key，地址请咨询犀牛鸟导师或查看活动通知。

### 2.2 验证 Key

```bash
curl https://tokenhub.tencentmaas.com/v1/models \
  -H "Authorization: Bearer YOUR_API_KEY"
```

预期返回包含 `hy3` 的模型列表。如果返回 401，请检查 API Key 是否正确。

---

## 3. 最小可运行示例

### 3.1 cURL

```bash
curl https://tokenhub.tencentmaas.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -d '{
    "model": "hy3",
    "messages": [
      {"role": "user", "content": "你好！请简单介绍一下你自己。"}
    ],
    "temperature": 0.9,
    "top_p": 1.0
  }'
```

**示例输出：**

```json
{
  "id": "chatcmpl-abc123",
  "object": "chat.completion",
  "created": 1717008000,
  "model": "hy3",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "你好！我是 Hy3，由腾讯混元团队研发的大型语言模型。我采用混合专家（MoE）架构，总参数量 295B，激活参数 21B。我支持中英文对话、代码编写、数学推理、工具调用等功能，很高兴为你服务！"
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 20,
    "completion_tokens": 68,
    "total_tokens": 88
  }
}
```

### 3.2 Python（OpenAI SDK）

```python
from openai import OpenAI

# 初始化客户端
client = OpenAI(
    base_url="https://tokenhub.tencentmaas.com/v1",
    api_key="YOUR_API_KEY",  # 替换为你的 API Key
)

# 发起请求
response = client.chat.completions.create(
    model="hy3",
    messages=[
        {"role": "user", "content": "你好！请简单介绍一下你自己。"},
    ],
    temperature=0.9,
    top_p=1.0,
)

# 解析响应
print(response.choices[0].message.content)
print(f"Tokens used: {response.usage.total_tokens}")
```

**安装依赖：**

```bash
pip install openai
```

---

## 4. 核心参数说明

| 参数 | 类型 | 默认值 | 说明 |
|:---|:---|:---|:---|
| `model` | `string` | — | 模型名，固定为 `"hy3"` |
| `messages` | `array` | — | 对话消息列表，每条消息包含 `role`（`system` / `user` / `assistant` / `tool`）和 `content` |
| `temperature` | `float` | 0.9 | 采样温度。**推荐 0.9**。范围 [0, 2]，越高输出越多样，越低越确定 |
| `top_p` | `float` | 1.0 | 核采样（nucleus sampling）。**推荐 1.0**。范围 (0, 1] |
| `max_tokens` | `int` | — | 生成的最大 token 数。不设则模型自动决定（最大 256K 上下文） |
| `stop` | `string` / `array` | — | 停止词。遇到停止词时立即终止生成。例如 `["\n\n"]` 或 `["###"]` |
| `tools` | `array` | — | 工具定义列表，格式遵循 OpenAI Function Calling 规范 |
| `tool_choice` | `string` / `object` | `"auto"` | 工具选择策略：`"auto"`（默认）、`"none"`、`"required"`，或指定 `{"type": "function", "function": {"name": "xxx"}}` |
| `stream` | `bool` | `false` | 是否启用流式输出。`true` 时返回 SSE 事件流 |
| `extra_body` | `dict` | — | **Hy3 特有**：用于传递 `reasoning_effort` 等参数（仅 Python SDK） |

### 4.1 `extra_body` 说明

Hy3 的思考模式通过 `extra_body` 传递：

```python
extra_body={"reasoning_effort": "no_think"}
```

`reasoning_effort` 可选值见 [第 5 节](#5-思考模式reasoning-mode)。

> **注意**：使用 `curl` 时，直接将 `reasoning_effort` 放在请求体的顶层即可。

---

## 5. 思考模式（Reasoning Mode）

Hy3 支持三种思考模式，通过 `reasoning_effort` 参数控制：

| 值 | 说明 | 适用场景 |
|:---|:---|:---|
| `"no_think"` | **默认模式**，直接回复，不进行深度思考 | 日常对话、翻译、摘要、简单问答 |
| `"low"` | 轻度思考，较短的思维链 | 中等复杂度推理、一般代码问题 |
| `"high"` | 深度思考，完整的思维链（Chain-of-Thought） | 数学证明、复杂编程、逻辑推理、多步规划 |

### 5.1 示例

**快思考 — 直接回复：**

```python
response = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "1+1=?"}],
    extra_body={"reasoning_effort": "no_think"},
)
print(response.choices[0].message.content)
# 输出：1+1=2
```

**慢思考 — 深度思维链：**

```python
response = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "请证明根号2是无理数。"}],
    extra_body={"reasoning_effort": "high"},
)
# 思考过程在 reasoning_content 中
reasoning = getattr(response.choices[0].message, "reasoning_content", None)
if reasoning:
    print(f"[思考过程]\n{reasoning}\n")
print(f"[最终回答]\n{response.choices[0].message.content}")
```

---

## 6. 工具调用（Tool Calling）

Hy3 支持 OpenAI 兼容的 Function Calling。

### 6.1 工具定义示例

```python
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "获取指定城市的实时天气",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名，如 '北京'、'上海'",
                    },
                },
                "required": ["city"],
            },
        },
    }
]

response = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "北京今天天气怎么样？"}],
    tools=tools,
    tool_choice="auto",
)
# 检查是否有工具调用
msg = response.choices[0].message
if msg.tool_calls:
    for tc in msg.tool_calls:
        print(f"调用工具: {tc.function.name}, 参数: {tc.function.arguments}")
```

### 6.2 多轮工具循环

完整的工具调用 — 结果回传 — 模型回答流程参见 [examples/04-tool-calling](examples/04-tool-calling/)。

---

## 7. 流式输出（Streaming）

```python
stream = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "请用 Python 写一个快速排序。"}],
    stream=True,
)

for chunk in stream:
    if chunk.choices[0].delta.content is not None:
        print(chunk.choices[0].delta.content, end="", flush=True)
```

每个 chunk 的结构：

```json
{
  "id": "chatcmpl-abc123",
  "choices": [{"index": 0, "delta": {"content": "快速"}, "finish_reason": null}]
}
```

最后一个 chunk 包含 `finish_reason: "stop"` 和 `usage` 信息。

---

## 8. 常见报错排查

### 8.1 连接错误 / 网络不可达

```
APIConnectionError: Connection error.
```

**原因**：网络不通或 base_url 不正确。

**解决**：
1. 确认 base_url 为 `https://tokenhub.tencentmaas.com/v1`
2. 检查网络是否能访问外网
3. `curl https://tokenhub.tencentmaas.com/v1/models` 测试连通性

### 8.2 认证失败 (401)

```json
{"error": {"message": "Unauthorized", "type": "AuthenticationError"}}
```

**原因**：API Key 未设置或无效。

**解决**：
1. 检查请求头 `Authorization: Bearer YOUR_API_KEY` 中的 Key 是否正确
2. Python SDK：确认 `OpenAI(api_key="sk-...")` 中的 Key 正确
3. 确认 API Key 未过期

### 8.3 模型未找到 (404)

```json
{"error": {"message": "The model 'hy3' does not exist.", "type": "NotFoundError"}}
```

**原因**：请求中 `model` 参数拼写错误。

**解决**：确认 `model` 参数值为 `"hy3"`（小写）。

### 8.4 工具调用无响应

**现象**：模型直接返回文本而非调用工具。

**原因**：
1. `tool_choice` 设置为 `"none"`
2. 模型判断不需要调用工具
3. 工具描述不够清晰

**解决**：
1. 确认 `tool_choice` 为 `"auto"` 或 `"required"`
2. 检查工具描述是否清晰准确
3. 尝试将 `tool_choice` 设为 `"required"` 强制调用

### 8.5 推理内容缺失

**现象**：设置 `reasoning_effort="high"` 但 `reasoning_content` 为空。

**原因**：请求未正确传递 `reasoning_effort` 参数。

**解决**：
- Python SDK：使用 `extra_body={"reasoning_effort": "high"}` 传递参数
- 确认 `reasoning_effort` 值为 `"low"` 或 `"high"`（`"no_think"` 模式下无推理内容）

### 8.6 超时

```
openai.APITimeoutError: Request timed out.
```

**原因**：请求耗时过长（尤其是开启 `reasoning_effort="high"` 时）。

**解决**：
```python
client = OpenAI(
    base_url="https://tokenhub.tencentmaas.com/v1",
    api_key="YOUR_API_KEY",
    timeout=300.0,  # 设置更长的超时（秒）
)
```

### 8.7 速率限制 (429)

**现象**：请求返回 429 Too Many Requests。

**解决**：
- 降低请求频率
- 实现客户端重试逻辑（参见 [examples/06-error-handling](examples/06-error-handling/)）

---

## 9. 最佳实践

### 9.1 参数选择

| 场景 | temperature | reasoning_effort | 说明 |
|:---|:---|:---|:---|
| 日常对话、翻译 | 0.9 | `no_think` | 快速响应 |
| 代码生成 | 0.5–0.7 | `low` 或 `high` | 中等温度提高准确性 |
| 数学推理 | 0.3–0.5 | `high` | 低温 + 深度思考 |
| 创意写作 | 1.0–1.5 | `no_think` | 高温激发多样性 |
| 工具调用 | 0.3–0.5 | `no_think` | 低温确保工具选择的确定性 |

### 9.2 System Prompt

Hy3 的默认 system prompt 为空，可以根据需求自定义：

```python
messages = [
    {"role": "system", "content": "你是一个精通 Python 的编程助手，所有代码需包含类型注解和文档字符串。"},
    {"role": "user", "content": "写一个二叉树的遍历函数。"},
]
```

### 9.3 长文本处理

- Hy3 支持最长 256K 上下文，适合长文档分析、多轮对话
- 对于极长输入，建议分段处理以降低延迟
- 使用流式输出改善长响应的用户体验

### 9.4 错误重试

生产环境中建议实现指数退避重试：

```python
import time
from openai import OpenAI, APIError, APITimeoutError

def chat_with_retry(client, max_retries=3, **kwargs):
    for attempt in range(max_retries):
        try:
            return client.chat.completions.create(**kwargs)
        except APITimeoutError:
            if attempt == max_retries - 1:
                raise
            time.sleep(2 ** attempt)
        except APIError as e:
            if e.status_code >= 500 and attempt < max_retries - 1:
                time.sleep(2 ** attempt)
            else:
                raise
```

---

## 10. 下一步

- 📖 浏览 [examples/](examples/) 目录，按场景学习完整代码
- 🛠️ 查看 [模型微调指南](finetune/README_CN.md) 了解如何定制模型
- 💬 反馈问题：hunyuan_opensource@tencent.com
