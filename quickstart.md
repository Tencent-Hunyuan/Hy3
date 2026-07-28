# Hy3 API Quickstart

本指南面向希望调用 Hy3、但不一定具备本地部署条件的开发者：

- **5 分钟**：使用一个可访问的 OpenAI-compatible endpoint 完成首次调用。
- **30 分钟**：通过 6 个可独立运行的示例掌握多轮对话、流式输出、延迟测量、工具调用、思考模式和错误重试。

> Hy3 是 295B 参数的 MoE 模型。从零部署模型不属于“5 分钟调用”范围。没有多卡环境时，可使用腾讯云 TokenHub 或团队已经部署好的服务。

## 1. API 基础信息

| 配置 | 腾讯云 TokenHub | 自部署 vLLM/SGLang |
|---|---|---|
| Base URL | `https://tokenhub.tencentmaas.com/v1` | `http://127.0.0.1:8000/v1` |
| API Key | 在 TokenHub 控制台创建 | 默认可使用 `EMPTY` |
| Model | `hy3` | 默认 `hy3`，以 `--served-model-name` 为准 |
| 协议 | OpenAI Chat Completions / Responses、Anthropic Messages | OpenAI-compatible Chat Completions |
| 速率限制 | 默认 Hy3 服务当前为 60 RPM、1,000,000 TPM；以控制台为准 | 由部署者或 API 网关配置 |

TokenHub 的开通、计费、额度和限流可能变化，请以[腾讯云 TokenHub 控制台](https://console.cloud.tencent.com/tokenhub/models/detail?modelId=hy3)显示为准。不要把 API Key 写入代码、日志、提交记录或截图。

## 2. 5 分钟完成第一次调用

### 2.1 准备环境

需要 Python 3.10 或更高版本。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install "openai>=1.30.0,<3"
```

设置环境变量。以下使用腾讯云 TokenHub：

```bash
export HY3_BASE_URL="https://tokenhub.tencentmaas.com/v1"
export HY3_API_KEY="替换为你的 API Key"
export HY3_MODEL="hy3"
```

如果调用已经部署在本机的 vLLM/SGLang：

```bash
export HY3_BASE_URL="http://127.0.0.1:8000/v1"
export HY3_API_KEY="EMPTY"
export HY3_MODEL="hy3"
```

### 2.2 curl

```bash
curl "$HY3_BASE_URL/chat/completions" \
  -H "Authorization: Bearer $HY3_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "hy3",
    "messages": [
      {"role": "user", "content": "你好，请用一句话介绍自己。"}
    ],
    "temperature": 0.9,
    "top_p": 1.0,
    "max_tokens": 256
  }'
```

成功响应的主要结构如下。生成内容和 token 数会随请求变化：

```json
{
  "id": "chatcmpl-example",
  "object": "chat.completion",
  "model": "hy3",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "你好，我是 Hy3……"
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 13,
    "completion_tokens": 24,
    "total_tokens": 37
  }
}
```

重点检查：

- `choices[0].message.content`：最终文本。
- `choices[0].finish_reason`：`stop` 表示正常结束，`length` 表示输出达到限制，`tool_calls` 表示需要执行工具。
- `usage`：输入、输出和总 token 数；部分自部署服务可能不返回。
- `id`：请求标识，排查服务端问题时应记录。

### 2.3 Python OpenAI SDK

```python
import os
from openai import OpenAI

client = OpenAI(
    api_key=os.environ["HY3_API_KEY"],
    base_url=os.environ["HY3_BASE_URL"],
)

response = client.chat.completions.create(
    model=os.getenv("HY3_MODEL", "hy3"),
    messages=[
        {"role": "user", "content": "你好，请用一句话介绍自己。"},
    ],
    temperature=0.9,
    top_p=1.0,
    max_tokens=256,
)

choice = response.choices[0]
print(choice.message.content)
print("finish_reason:", choice.finish_reason)
print("usage:", response.usage)
print("request_id:", response.id)
```

也可以直接运行第一个示例：

```bash
python examples/api/01_basic_chat.py
```

## 3. 常用参数

| 参数 | 类型 | 作用与建议 |
|---|---|---|
| `temperature` | float | 控制随机性。Hy3 仓库推荐 `0.9`。值越低通常越稳定。 |
| `top_p` | float | 核采样概率阈值，Hy3 仓库推荐 `1.0`。通常不要同时大幅调整 `temperature` 和 `top_p`。 |
| `max_tokens` | int | 最大输出 token 数。思考 token 和最终答案可能共享额度；出现 `finish_reason="length"` 时应调大。 |
| `stop` | string / string[] | 命中任一停止序列时结束生成。TokenHub 最多支持 4 个；不要用可能意外出现在正常回答中的短字符串。 |
| `tools` | array | 声明模型可以选择的函数及其 JSON Schema。模型只生成调用意图，客户端仍须执行函数并回传 `role="tool"` 消息。 |
| `tool_choice` | string / object | `auto` 自动选择、`none` 禁止调用、`required` 强制调用，或指定一个函数。 |
| `parallel_tool_calls` | bool | 是否允许一次返回多个工具调用；调试多轮循环时可先设为 `false`。 |

### 思考模式

TokenHub 使用顶层 `thinking` 与 `reasoning_effort`。OpenAI SDK 尚未显式声明的兼容字段可通过 `extra_body` 发送：

```python
response = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "解决这个推理问题……"}],
    max_tokens=2048,
    extra_body={
        "thinking": {"type": "enabled"},
        "reasoning_effort": "high"
    },
)
```

关闭：

```python
extra_body={"thinking": {"type": "disabled"}}
```

自部署 vLLM/SGLang 使用仓库部署配方中的 chat template 参数：

```python
extra_body={
    "chat_template_kwargs": {
        "reasoning_effort": "high"  # 或 no_think / low
    }
}
```

不同推理引擎可能通过 `reasoning_content`、其他扩展字段或仅通过最终答案体现推理。客户端应兼容字段缺失，不能假定服务一定暴露完整思考文本。

## 4. 30 分钟示例路径

在仓库根目录执行：

```bash
python -m pip install -r examples/api/requirements.txt
python examples/api/01_basic_chat.py
python examples/api/02_streaming.py
python examples/api/03_latency_comparison.py --runs 3
python examples/api/04_tool_calling.py
python examples/api/05_reasoning_mode.py
python examples/api/06_error_handling_retry.py
```

| 示例 | 能力 | 文档 |
|---|---|---|
| 01 | 单轮与多轮对话 | [01_basic_chat.md](examples/api/01_basic_chat.md) |
| 02 | 流式请求、逐 chunk 解析与重组 | [02_streaming.md](examples/api/02_streaming.md) |
| 03 | 非流式总耗时、流式 TTFT 与总耗时 | [03_latency_comparison.md](examples/api/03_latency_comparison.md) |
| 04 | 一次工具调用与有上限的多轮工具循环 | [04_tool_calling.md](examples/api/04_tool_calling.md) |
| 05 | 思考模式开/关对比 | [05_reasoning_mode.md](examples/api/05_reasoning_mode.md) |
| 06 | 超时、限流和网络错误的重试与退避 | [06_error_handling_retry.md](examples/api/06_error_handling_retry.md) |

## 5. 常见错误排查

### 连接失败、DNS 错误或 `APIConnectionError`

- 确认 `HY3_BASE_URL` 可访问且包含 `/v1`。
- 自部署时确认服务已经启动、端口正确、防火墙允许访问。
- 检查代理、DNS 和 TLS 证书。
- 网络错误通常可以进行有限次数的指数退避重试。

### `401` / `403`

- API Key 不存在、已失效、复制时包含空格，或无权访问该服务。
- TokenHub Key 不能使用自部署示例中的 `EMPTY` 代替。
- 检查 Key 是否属于当前账号和地域，并在控制台重新创建；不要在 issue 中粘贴 Key。
- 身份验证错误不应自动重试。

### `404`

- Base URL 可能缺少 `/v1`，或代码重复拼接了 `/chat/completions`。
- `model` 必须与服务 ID 一致。平台默认服务使用 `hy3`，自定义服务可能是 `ep-xxxxxxxx`。

### `400`

- 检查参数范围、消息顺序和 JSON 类型。
- `tools[].function.parameters` 必须是有效 JSON Schema。
- 工具结果必须携带与请求一致的 `tool_call_id`。
- 区分 TokenHub 与自部署服务的思考模式字段。

### `408` / 超时 / `504`

- 深度思考、长上下文或较大的 `max_tokens` 需要更长超时。
- 可有限重试，但应设置最大尝试次数。
- 若请求可能产生外部副作用，应使用幂等键或在业务侧去重。

### `429`

- 达到账号、套餐或服务的速率/并发限制。
- 优先遵守响应头 `Retry-After`，否则使用带随机抖动的指数退避。
- 降低并发、缩短上下文，或在控制台确认额度。

### `5xx`

- 记录 HTTP 状态、响应体中的错误码和 request ID。
- 对 `500`、`502`、`503`、`504` 做有限重试。
- 持续失败时携带 request ID 联系服务提供方。

### 内容为空或提前结束

- 检查 `finish_reason`。
- `length`：调大 `max_tokens`，特别是开启思考模式时。
- `tool_calls`：读取并执行 `message.tool_calls`，不要只打印 `content`。
- 检查 `stop` 是否过早命中。

## 6. 安全与生产建议

- Key 仅通过环境变量或密钥管理服务注入。
- 提交前运行 `git diff`，确认没有 Key、内部地址或真实用户数据。
- 记录 request ID、耗时、状态码和 token 使用量，不记录密钥。
- 对工具参数做 JSON 校验和业务级权限检查；不要直接执行模型生成的 shell、SQL 或任意代码。
- 为工具循环设置最大轮数，为所有请求设置超时和最大重试次数。
