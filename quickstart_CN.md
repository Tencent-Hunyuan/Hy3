# Hy3 API 快速开始

Hy3 通过 vLLM 或 SGLang 部署后，提供 OpenAI 兼容的 API 接口。本文介绍基础信息、最小可运行示例、核心参数与常见报错排查。

## 一、基础信息

| 项目 | 值 |
| --- | --- |
| 协议 | OpenAI 兼容 Chat Completions（`/v1/chat/completions`） |
| Base URL | `http://127.0.0.1:8000/v1` |
| API Key | `EMPTY`（本地部署默认无需鉴权） |
| 模型名称 | `hy3` |
| 上下文长度 | 256K |

Base URL 与端口为本地自部署（vLLM / SGLang）默认值。API Key 使用占位值 `EMPTY` 表示无需鉴权；若部署端启用了鉴权，请替换为实际密钥。

**速率限制**：本地自部署服务默认不设置统一限速，实际并发与请求频次由部署所用推理框架及其启动参数决定。如通过自建网关或反向代理转发，限速策略以网关配置为准。

## 二、最小可运行示例

### cURL

```bash
curl http://127.0.0.1:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer EMPTY" \
  -d '{
    "model": "hy3",
    "messages": [{"role": "user", "content": "你好！请简单介绍一下你自己。"}],
    "temperature": 0.9,
    "top_p": 1.0,
    "chat_template_kwargs": {"reasoning_effort": "no_think"}
  }'
```

思考模式参数 `reasoning_effort` 通过 `chat_template_kwargs` 透传。

### Python（openai SDK）

```python
from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:8000/v1", api_key="EMPTY")

response = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "你好！请简单介绍一下你自己。"}],
    temperature=0.9,
    top_p=1.0,
    extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}},
)

print(response.choices[0].message.content)
```

Hy3 未提供专有 SDK，直接复用官方 `openai` 客户端（或任意 OpenAI 兼容客户端）即可。开启思考模式后，思维链内容位于响应字段 `reasoning_content`。

## 三、核心参数

| 参数 | 类型 | 默认值 / 推荐值 | 说明 |
| --- | --- | --- | --- |
| `temperature` | float | `0.9` | 采样温度 |
| `top_p` | float | `1.0` | 核采样阈值 |
| `max_tokens` | int | 未设置（上限受 256K 上下文约束） | 单次回复最大生成 token 数 |
| `stop` | string / array | 未设置 | 生成停止序列 |
| `tools` | array | — | 工具调用；部署时需开启 `--enable-auto-tool-choice` 并指定解析器（`hy_v3` / `hunyuan`） |
| `reasoning_effort` | string | 取决于部署（建议显式设置） | 思考模式开关：`no_think`（快思考）、`low`、`high`（深度思维链） |

思考模式：`reasoning_effort` 可选 `no_think`、`low`、`high`。其默认值取决于部署时使用的 chat template——README 的 Quickstart 示例使用 `no_think`（直接回复），而部分部署默认采用慢思考（`high`）。为保证行为可预期，建议始终显式设置 `reasoning_effort`。该参数通过 `chat_template_kwargs` 透传（Python SDK 使用 `extra_body`）。开启后思维链内容以 `reasoning_content` 字段返回。

## 四、常见报错排查

### 401 Authentication Error

- **原因**：部署端启用了鉴权但调用方仍使用 `EMPTY`；`Authorization` 头缺失或格式错误；密钥与部署端不一致。
- **排查**：本地默认部署无需鉴权，可省略 `Authorization` 头或保持 `api_key="EMPTY"`；若已启用鉴权，确认使用正确的 Bearer 密钥，并核对 Base URL 指向正确的服务实例。

### 429 Rate Limit Error

- **原因**：网关 / 代理层设置了限速；并发过高导致推理框架排队溢出；GPU 显存或并发序列数不足。
- **排查**：本地服务默认无限速，优先检查代理层阈值并按需调高；降低客户端并发，采用指数退避重试；调整部署框架并发参数或扩容 GPU。

### 500 / 503 Server Error

- **原因**：服务未启动、加载中或已崩溃；GPU 显存不足（OOM）；请求体非法（如 `reasoning_effort` 取值错误）；`model` 字段与暴露的模型名（`hy3`）不一致。
- **排查**：通过 `/health`（vLLM）或 `/v1/models` 确认服务就绪；查看进程日志排查 OOM；核对 `model="hy3"` 与 `reasoning_effort` 合法取值；降低 `max_tokens` 或并发以缓解显存压力。

## 附录：本地部署最简启动（vLLM）

```bash
vllm serve tencent/Hy3 \
  --tensor-parallel-size 8 \
  --tool-call-parser hy_v3 \
  --reasoning-parser hy_v3 \
  --enable-auto-tool-choice \
  --port 8000 \
  --served-model-name hy3
```
