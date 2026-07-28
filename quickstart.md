# Hy3 API Quickstart

> 5 分钟跑通第一次调用，半小时上手主要能力。

## 目录

- [1. 基础信息](#1-基础信息)
- [2. 快速开始](#2-快速开始)
- [3. 参数说明](#3-参数说明)
- [4. 示例代码](#4-示例代码)
- [5. 常见报错排查](#5-常见报错排查)
- [6. 完整示例集合](#6-完整示例集合)

---

## 1. 基础信息

### API 接入点

Hy3 可通过以下平台调用：

| 平台 | Base URL | 模型名 (model) | 备注 |
|------|----------|----------------|------|
| **TokenHub** (腾讯云) | `https://tokenhub.tencentmaas.com/v1` | `hy3` | 推荐，原生支持全部 Hy3 特性 |
| **OpenRouter** | `https://openrouter.ai/api/v1` | `tencent/hy3` | 兼容 OpenAI 格式，有免费额度 |

### API Key

| 平台 | 获取方式 |
|------|----------|
| **TokenHub** | 登录 [TokenHub 控制台](https://console.cloud.tencent.com/tokenhub/apikey) → API Key 管理 → 创建 API Key |
| **OpenRouter** | 登录 [OpenRouter](https://openrouter.ai/keys) → API Keys → 创建 Key |

**安全提醒:** 请勿将 API Key 硬编码在代码中，推荐使用环境变量或 `.env` 文件。

### 模型规格

| 属性 | 值 |
|------|------|
| 上下文窗口 | 256K tokens |
| 最大输入 | 192K tokens |
| 最大输出 | 128K tokens |
| 支持能力 | 深度思考、结构化输出、Function Calling、Cache 缓存 |

### 速率限制

| 平台 | 默认限制 |
|------|----------|
| TokenHub | 根据套餐不同，通常为 5~50 并发 |
| OpenRouter | 免费版通常有速率限制 (参考 OpenRouter 官方文档) |

> **建议:** 生产环境使用 TokenHub 原生 API 以获得最佳性能和完整功能支持。

---

## 2. 快速开始

### 准备工作

安装 Python 依赖:

```bash
pip install openai python-dotenv
```

设置环境变量:

```bash
# Linux / macOS
export OPENROUTER_API_KEY="sk-or-..."   # OpenRouter
# 或
export TOKENHUB_API_KEY="sk-..."         # TokenHub

# Windows (PowerShell)
$env:OPENROUTER_API_KEY="sk-or-..."
```

或在项目根目录创建 `.env` 文件:

```env
OPENROUTER_API_KEY=sk-or-...
# 或
TOKENHUB_API_KEY=sk-...
```

### 最小可运行示例 (Python + OpenAI SDK)

```python
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),  # 或 TOKENHUB_API_KEY
    base_url="https://openrouter.ai/api/v1",  # 或 https://tokenhub.tencentmaas.com/v1
)

response = client.chat.completions.create(
    model="tencent/hy3",                       # TokenHub 使用 "hy3"
    messages=[
        {"role": "user", "content": "你好！请简单介绍一下 Hy3 模型。"},
    ],
    temperature=0.7,
    max_tokens=512,
)

print(response.choices[0].message.content)
```

### 最小可运行示例 (cURL)

```bash
# OpenRouter
curl https://openrouter.ai/api/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $OPENROUTER_API_KEY" \
  -d '{
    "model": "tencent/hy3",
    "messages": [
      {"role": "user", "content": "你好！请简单介绍一下 Hy3 模型。"}
    ],
    "temperature": 0.7,
    "max_tokens": 512
  }'
```

```bash
# TokenHub
curl https://tokenhub.tencentmaas.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKENHUB_API_KEY" \
  -d '{
    "model": "hy3",
    "messages": [
      {"role": "user", "content": "你好！请简单介绍一下 Hy3 模型。"}
    ],
    "temperature": 0.7,
    "max_tokens": 512
  }'
```

---

## 3. 参数说明

### 标准参数

| 参数 | 类型 | 默认值 | 范围 | 说明 |
|------|------|--------|------|------|
| `temperature` | float | 0.7 | 0.0 ~ 2.0 | 生成随机性。越低越确定，越高越多样。推荐 0.7~0.9 |
| `top_p` | float | 1.0 | 0.0 ~ 1.0 | 核采样。累积概率阈值，建议与 temperature 配合使用 |
| `max_tokens` | int | 4096 | 1 ~ 131072 | 最大输出 token 数，包含思考过程 |
| `stop` | string / array | null | - | 停止词，遇到指定内容后停止生成 |
| `stream` | bool | false | - | 是否启用流式输出 |
| `presence_penalty` | float | 0.0 | -2.0 ~ 2.0 | 话题重复惩罚，正值鼓励谈论新话题 |
| `frequency_penalty` | float | 0.0 | -2.0 ~ 2.0 | 词频惩罚，正值降低重复用词 |
| `n` | int | 1 | 1 ~ 5 | 每个 prompt 生成几个候选回答 |
| `seed` | int | null | - | 固定随机种子，使结果可复现 |

### 思考模式 (Reasoning) 参数

Hy3 支持通过 `extra_body` 控制思考模式（TokenHub 原生 API / vLLM 部署版支持，OpenRouter 可能不兼容此参数）：

```python
response = client.chat.completions.create(
    model="hy3",  # 或 "tencent/hy3"
    messages=[{"role": "user", "content": "..."}],
    extra_body={
        "chat_template_kwargs": {
            "reasoning_effort": "no_think"  # "no_think" | "low" | "high"
        }
    },
)
```

| `reasoning_effort` | 说明 | 适用场景 |
|--------------------|------|----------|
| `"no_think"` (默认) | 直接回答，不展示思考过程 | 闲聊、信息查询、简单问答 |
| `"low"` | 轻度思考，快速推理 | 中等复杂度的分析任务 |
| `"high"` | 深度思考，完整推理链 | 数学题、编程、逻辑推理、复杂决策 |

> **提示:** 若平台不支持 `extra_body`，可通过 System Prompt 间接控制推理行为，详见 [example 05: reasoning mode](examples/05_reasoning_mode.py)。

### Function Calling (工具调用) 参数

```python
response = client.chat.completions.create(
    model="tencent/hy3",
    messages=[{"role": "user", "content": "..."}],
    tools=[{                           # 定义可用工具
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "获取天气信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {"type": "string"}
                },
                "required": ["location"]
            }
        }
    }],
    tool_choice="auto",                # "auto" | "none" | {"type":"function","function":{"name":"..."}}
)
```

### TokenHub 自定义参数

以下参数可在 `extra_body` 中传递（仅 TokenHub 原生 API 支持）：

```python
extra_body={
    "enable_enhancement": True,   # 是否启用增强能力
}
```

---

## 4. 示例代码

以下是最常用的几种调用模式，完整代码见 [examples/](./examples/) 目录。

### 单轮对话

```python
response = client.chat.completions.create(
    model="tencent/hy3",
    messages=[{"role": "user", "content": "你好"}],
)
print(response.choices[0].message.content)
```

### 多轮对话

```python
messages = [
    {"role": "user", "content": "世界上最高的山是哪座？"},
    {"role": "assistant", "content": "珠穆朗玛峰。"},
    {"role": "user", "content": "第二高的呢？"},
]
response = client.chat.completions.create(model="tencent/hy3", messages=messages)
print(response.choices[0].message.content)
```

### 流式输出 (推荐用于对话 UI)

```python
stream = client.chat.completions.create(
    model="tencent/hy3",
    messages=[{"role": "user", "content": "写一首关于 AI 的诗"}],
    stream=True,
)
for chunk in stream:
    if chunk.choices[0].delta.content:
        print(chunk.choices[0].delta.content, end="")
```

### 函数调用 (Tool Calling)

完整的多轮工具循环见 [examples/04_tool_calling.py](./examples/04_tool_calling.py)，核心步骤：

1. 定义 `tools` 描述函数 Schema
2. 模型返回 `tool_calls` 指明要调用的函数和参数
3. 本地执行函数，将结果以 `role: "tool"` 注入回消息列表
4. 再次请求模型，生成最终回答

### 提取响应信息

```python
completion = client.chat.completions.create(...)

# 模型回复文本
content = completion.choices[0].message.content

# 结束原因: "stop" | "length" | "tool_calls" | "content_filter"
finish_reason = completion.choices[0].finish_reason

# Token 用量统计
usage = completion.usage
print(f"Prompt: {usage.prompt_tokens}, Completion: {usage.completion_tokens}, Total: {usage.total_tokens}")

# 模型名 (实际使用的)
model = completion.model

# 请求 ID (可用于排查问题)
request_id = completion.id
```

---

## 5. 常见报错排查

| 错误 | HTTP 状态码 | 常见原因 | 解决方案 |
|------|-------------|----------|----------|
| `AuthenticationError` | 401 | API Key 无效或未设置 | 检查 API Key 是否正确，是否设置了 `Authorization` 头 |
| `RateLimitError` | 429 | 请求频率超过限制 | 改用流式、增加请求间隔、升级套餐、使用指数退避重试 |
| `BadRequestError` | 400 | 请求参数错误 | 检查 `model` 名称、`messages` 格式、参数取值范围 |
| `APITimeoutError` | - | 请求超时 | 增加 `timeout` 值、缩短 `max_tokens`、检查网络连接 |
| `APIConnectionError` | - | 网络连接失败 | 检查网络、代理设置、API 域名是否可访问 |
| `InternalServerError` | 500 | 服务端异常 | 等待一段时间后重试，若持续出现请联系平台支持 |
| `ContentFilterError` | 400 | 内容被安全策略拦截 | 调整 prompt 内容，避免违规或敏感话题 |

### 排查 Checklist

- [ ] API Key 已设置正确
- [ ] Base URL 正确（区分 TokenHub 和 OpenRouter）
- [ ] Model 名称正确（`hy3` vs `tencent/hy3`）
- [ ] `messages` 格式符合 OpenAI 规范
- [ ] 网络连接正常（国内用户可能需要配置代理访问 OpenRouter）
- [ ] 请求频率未超过限制
- [ ] 使用流式时正确处理了 chunk 格式
- [ ] 使用工具调用时正确装配了 `tool_call_id`

### 推荐的重试策略

对于可重试的错误（超时、限流、服务端错误），建议使用**指数退避 (Exponential Backoff)**：

```
第 1 次失败 → 等待 1 秒 + 随机抖动
第 2 次失败 → 等待 2 秒 + 随机抖动
第 3 次失败 → 等待 4 秒 + 随机抖动
第 4 次失败 → 等待 8 秒 + 随机抖动
```

完整实现见 [examples/06_error_handling_retry.py](./examples/06_error_handling_retry.py)。

---

## 6. 完整示例集合

`examples/` 目录下包含 6 个完整的可运行示例：

| 文件 | 演示内容 | 运行方式 |
|------|----------|----------|
| [01_basic_chat.py](./examples/01_basic_chat.py) | 单轮 / 多轮对话 | `python 01_basic_chat.py` |
| [02_streaming.py](./examples/02_streaming.py) | 流式请求 + chunk 解析 | `python 02_streaming.py` |
| [03_non_streaming_vs_streaming.py](./examples/03_non_streaming_vs_streaming.py) | 非流式 vs 流式性能对比 | `python 03_non_streaming_vs_streaming.py` |
| [04_tool_calling.py](./examples/04_tool_calling.py) | 工具调用 + 多轮循环 | `python 04_tool_calling.py` |
| [05_reasoning_mode.py](./examples/05_reasoning_mode.py) | 思考模式开关对比 | `python 05_reasoning_mode.py` |
| [06_error_handling_retry.py](./examples/06_error_handling_retry.py) | 错误处理与重试策略 | `python 06_error_handling_retry.py` |

所有示例都支持通过 `--help` 查看运行参数。运行前请确保已设置 API Key 环境变量。
