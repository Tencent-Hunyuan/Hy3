# Hy3 API Quickstart

目标：**5 分钟完成第一次调用，半小时上手对话、流式、工具调用、思考模式和重试**。

本指南使用 OpenAI 兼容的 Chat Completions API，同时支持腾讯云 TokenHub 托管服务与仓库 README 中的 vLLM/SGLang 自部署服务。示例代码位于 [`examples/api`](./examples/api/README.md)。

## 1. 基础信息

| 配置 | TokenHub 托管服务 | 本地自部署 |
|---|---|---|
| Base URL | 广州：`https://tokenhub.tencentmaas.com/v1`；新加坡：`https://tokenhub-intl.tencentmaas.com/v1` | `http://127.0.0.1:8000/v1` |
| 完整端点 | `<base_url>/chat/completions` | `<base_url>/chat/completions` |
| API Key | 在 TokenHub 控制台创建，通过 `Authorization: Bearer` 鉴权 | 通常使用任意非空值，例如 `EMPTY` |
| Model | 默认服务 ID 为 `hy3`；也可先调用 `GET /v1/models` 核对 | README 启动命令的 `--served-model-name hy3` |
| 速率限制 | 由账号、在线推理服务与限流策略决定；以控制台配置为准 | 无仓库级固定值，受 GPU、服务参数和网关限制 |

> 托管服务不支持跨地域调用，请让 Base URL 与服务开通地域一致。速率限制可能动态调整，不要把某个账号观测到的 RPM/TPM 写死在程序中；收到 `429` 时应遵守 `Retry-After` 并退避。

权威参考：[TokenHub API 使用说明](https://cloud.tencent.com/document/product/1823/130078)、[语言模型调用概览](https://cloud.tencent.com/document/product/1823/130079)、[Hy3 仓库部署说明](./README_CN.md#推理和部署)。

## 2. 5 分钟完成第一次调用

### 2.1 创建并保护 API Key

按照 [TokenHub API Key 管理](https://cloud.tencent.com/document/product/1823/130090) 创建 Key。不要把 Key 写进代码、命令历史、日志或 Git 提交。

Bash/zsh：

```bash
export HY3_BASE_URL="https://tokenhub.tencentmaas.com/v1"
export HY3_API_KEY="<你的 TokenHub API Key>"
export HY3_MODEL="hy3"
export HY3_API_STYLE="tokenhub"
```

PowerShell：

```powershell
$env:HY3_BASE_URL = "https://tokenhub.tencentmaas.com/v1"
$env:HY3_API_KEY = "<你的 TokenHub API Key>"
$env:HY3_MODEL = "hy3"
$env:HY3_API_STYLE = "tokenhub"
```

自部署服务把 Base URL 改为 `http://127.0.0.1:8000/v1`，API Key 改为 `EMPTY`，API style 改为 `self_hosted`。请先按根目录 README 启动 vLLM 或 SGLang。

### 2.2 用 curl 调用

下面是发送给 TokenHub 的完整请求。自部署服务的思考模式字段不同，见[参数说明](#3-参数说明)。

```bash
curl -sS "$HY3_BASE_URL/chat/completions" \
  -H "Authorization: Bearer $HY3_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "hy3",
    "messages": [
      {"role": "user", "content": "请用一句话介绍你自己。"}
    ],
    "temperature": 0.9,
    "top_p": 1.0,
    "max_tokens": 256,
    "thinking": {"type": "disabled"},
    "stream": false
  }'
```

最小响应结构如下；实际文本、ID、时间和 token 数会变化：

```json
{
  "id": "chatcmpl-example",
  "object": "chat.completion",
  "model": "hy3",
  "choices": [{
    "index": 0,
    "message": {"role": "assistant", "content": "我是 Hy3，可以协助完成推理、编程和智能体任务。"},
    "finish_reason": "stop"
  }],
  "usage": {"prompt_tokens": 16, "completion_tokens": 25, "total_tokens": 41}
}
```

### 2.3 用 Python OpenAI SDK 调用

```bash
python -m pip install "openai>=1.40.0,<3"
```

保存为 `quickstart_demo.py`：

```python
import os
from openai import OpenAI

client = OpenAI(
    base_url=os.environ["HY3_BASE_URL"],
    api_key=os.environ["HY3_API_KEY"],
    timeout=120,
)

response = client.chat.completions.create(
    model=os.getenv("HY3_MODEL", "hy3"),
    messages=[{"role": "user", "content": "请用一句话介绍你自己。"}],
    temperature=0.9,
    top_p=1.0,
    max_tokens=256,
    extra_body={"thinking": {"type": "disabled"}},
)

message = response.choices[0].message
print(message.content)
print(response.usage)
```

```bash
python quickstart_demo.py
```

仓库中的示例会根据 `HY3_API_STYLE` 自动生成正确的 TokenHub 或自部署思考参数。

## 3. 参数说明

| 参数 | 类型 | 说明 |
|---|---|---|
| `temperature` | number | 采样随机度。仓库 README 推荐 `0.9`。值越低通常越稳定。 |
| `top_p` | number | 核采样阈值。仓库 README 推荐 `1.0`。通常先固定一个采样参数，再调整另一个。 |
| `max_tokens` | integer | 本次最多生成的 token 数。输入加输出不能超过服务支持的上下文窗口。 |
| `stop` | string 或 string[] | 遇到指定文本时停止生成。停止文本通常不包含在输出里。 |
| `stream` | boolean | `true` 时以 SSE chunk 返回，适合 UI 和首 token 时延测量。 |
| `stream_options` | object | `{"include_usage": true}` 请求在最后的空 choices chunk 返回 usage。 |
| `tools` | array | OpenAI function tool schema；模型返回 `message.tool_calls`，应用执行后用 `role=tool` 回填。 |
| `tool_choice` | string/object | 通常使用 `auto`；本地服务需开启对应 tool parser。 |

### 思考模式

两种后端的参数不能混用：

| 目标 | TokenHub 请求体 | 自部署 vLLM/SGLang 请求体 |
|---|---|---|
| 关闭 | `"thinking":{"type":"disabled"}` | `"chat_template_kwargs":{"reasoning_effort":"no_think"}` |
| 快速思考 | `"thinking":{"type":"enabled"},"reasoning_effort":"low"` | `"chat_template_kwargs":{"reasoning_effort":"low"}` |
| 深度思考 | `"thinking":{"type":"enabled"},"reasoning_effort":"high"` | `"chat_template_kwargs":{"reasoning_effort":"high"}` |

TokenHub 还支持 `reasoning_effort="medium"`。开启后，`message.reasoning_content` 可能包含思考内容，`message.content` 是最终回答。SDK 未声明扩展字段时，使用 `getattr(message, "reasoning_content", None)` 安全访问。深度思考与多轮工具调用结合时，要把 assistant 消息中的 `reasoning_content` 和 `tool_calls` 一起回填。

参考：[TokenHub 深度思考](https://cloud.tencent.com/document/product/1823/131208)、[交错式思考模式](https://cloud.tencent.com/document/product/1823/130930)。

## 4. 常见报错排查

| 现象 | 常见原因 | 处理方式 |
|---|---|---|
| `401 Unauthorized` | Key 缺失、错误、停用，或 Key 无权访问 Hy3 | 核对地域、Key 状态和访问范围；不要打印完整 Key |
| `400` / invalid model | model/service ID 不存在或请求参数不受支持 | 带鉴权调用 `GET <base_url>/models`，确认 `hy3` 状态 |
| `404 Not Found` | Base URL 重复或缺少 `/v1`，端点拼接错误 | SDK 的 `base_url` 到 `/v1` 为止；不要包含 `/chat/completions` |
| `429 Too Many Requests` | 超过 RPM、TPM、并发或资源动态限制 | 降低并发，缩短输入/输出，遵守 `Retry-After`，指数退避 |
| `APITimeoutError` / `504` | 冷启动、网络慢、长推理或服务过载 | 调大 timeout、使用 streaming；只对幂等请求做有限重试 |
| `APIConnectionError` | DNS、代理、TLS、防火墙或本地服务未启动 | 检查网络；自部署先调用 `/v1/models` 做健康检查 |
| 输入过长 | 对话历史加输出预算超过窗口 | 裁剪/总结历史，降低 `max_tokens` |
| `reasoning_content` 为空 | 思考关闭、后端不返回该字段或任务未产生独立思考 | 检查 API style 与请求体；最终答案始终读取 `content` |
| 不返回 `tool_calls` | 工具描述不清或本地 parser 未开启 | 改善 schema；vLLM 启用 `--tool-call-parser hy_v3 --enable-auto-tool-choice` |
| 工具循环不结束 | 模型反复调用工具或应用未正确回填 | 原样回填 assistant tool_calls、匹配 `tool_call_id`，设置最大轮数 |

## 5. 半小时学习路线

```bash
python -m pip install -r examples/api/requirements.txt
python examples/api/01_basic_chat.py
python examples/api/02_streaming.py
python examples/api/03_latency_compare.py --warmup
python examples/api/04_tool_calling.py
python examples/api/05_reasoning_mode.py
python examples/api/06_error_handling.py
```

每个示例都有完整请求、响应解析和示例输出：

1. [Basic chat](./examples/api/01_basic_chat.md)
2. [Streaming](./examples/api/02_streaming.md)
3. [Non-streaming vs streaming](./examples/api/03_latency_compare.md)
4. [Tool calling](./examples/api/04_tool_calling.md)
5. [Reasoning mode](./examples/api/05_reasoning_mode.md)
6. [Error handling & retry](./examples/api/06_error_handling.md)
