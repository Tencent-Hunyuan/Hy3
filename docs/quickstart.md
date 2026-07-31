# Hy3 API Quickstart

面向开发者的 **5 分钟跑通第一次调用、半小时上手主要能力** 指南。更完整的示例见 [`examples/api/`](../examples/api/)。

> 官方协议说明：[TokenHub 混元调用指南](https://cloud.tencent.com/document/product/1823/132252) · [错误码](https://cloud.tencent.com/document/product/1823/131595)

---

## 1. 基础信息

| 项 | 值 |
|:---|:---|
| 协议 | OpenAI Chat Completions 兼容（另兼容 Responses / Anthropic Messages） |
| 模型名 | `hy3`（可选 `hy3-preview`） |
| 鉴权 | `Authorization: Bearer <API_KEY>` |
| 上下文窗口 | 256K（最大输入约 192K，最大输出约 128K） |
| 推荐采样 | `temperature=0.9`，`top_p=1.0` |

### Base URL

| 场景 | Base URL |
|:---|:---|
| 中国站 TokenHub | `https://tokenhub.tencentmaas.com/v1` |
| 国际站 TokenHub | `https://tokenhub-intl.tencentcloudmaas.com/v1` |
| 本地 vLLM / SGLang | `http://127.0.0.1:8000/v1`（`api_key` 可用占位符 `EMPTY`） |

完整聊天接口路径：`{BASE_URL}/chat/completions`。

### API Key

1. 注册并开通 [TokenHub](https://console.cloud.tencent.com/tokenhub)
2. 在 [API Key 管理](https://console.cloud.tencent.com/tokenhub/apikey) 创建 Key
3. 导出环境变量（勿把 Key 写入仓库）：

```bash
# Linux / macOS
export HY3_API_KEY="sk-xxxx"
export HY3_BASE_URL="https://tokenhub.tencentmaas.com/v1"   # 或国际站 / 本地地址
export HY3_MODEL="hy3"

# Windows PowerShell
$env:HY3_API_KEY="sk-xxxx"
$env:HY3_BASE_URL="https://tokenhub.tencentmaas.com/v1"
$env:HY3_MODEL="hy3"
```

本地自建服务时可将 `HY3_API_KEY` 设为 `EMPTY`。

### 速率限制

TokenHub 按**模型差异化**配置 RPM / TPM / TPD / 并发等限额，**以控制台「模型详情 → 调用规则 / 限流说明」为准**（无统一全平台数字）。

| 现象 | 含义 | 建议 |
|:---|:---|:---|
| HTTP `429` + `429001`~`429006` | 触发速率 / 配额限流 | 读取响应头 `Retry-After`（秒）后退避重试；或降频 / 申请提额 |
| HTTP `402` / 欠费相关码 | 免费额度耗尽或欠费 | 控制台开启后付费或充值 |
| 监控 TTFT / RPM / TPM | 控制台「模型监控」 | 接近阈值前提前扩容或排队 |

限流示例响应：

```json
{
  "error": {
    "code": 429001,
    "message": "The request rate exceeds the current model ... limit ...",
    "message_zh": "请求速率超过当前模型 ... 阈值 ...",
    "request_id": "req-xxxx"
  }
}
```

---

## 2. 五分钟：第一次调用

### 依赖

```bash
pip install "openai>=1.40.0"
```

### curl

```bash
curl -X POST "${HY3_BASE_URL}/chat/completions" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${HY3_API_KEY}" \
  -d '{
    "model": "hy3",
    "messages": [
      {"role": "user", "content": "你好！请用一句话介绍你自己。"}
    ],
    "temperature": 0.9,
    "top_p": 1.0,
    "stream": false
  }'
```

### Python（OpenAI SDK）

```python
import os
from openai import OpenAI

client = OpenAI(
    api_key=os.environ["HY3_API_KEY"],
    base_url=os.environ.get("HY3_BASE_URL", "https://tokenhub.tencentmaas.com/v1"),
)

response = client.chat.completions.create(
    model=os.environ.get("HY3_MODEL", "hy3"),
    messages=[
        {"role": "user", "content": "你好！请用一句话介绍你自己。"},
    ],
    temperature=0.9,
    top_p=1.0,
)
print(response.choices[0].message.content)
print("usage:", response.usage)
```

### 响应解析要点

```json
{
  "id": "...",
  "object": "chat.completion",
  "model": "hy3",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "你好！我是腾讯混元团队研发的 Hy ..."
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 22,
    "completion_tokens": 50,
    "total_tokens": 72,
    "completion_tokens_details": {"reasoning_tokens": 0}
  }
}
```

- 正文：`response.choices[0].message.content`
- 结束原因：`finish_reason`（`stop` / `tool_calls` / `length` 等）
- Token：`response.usage`；思考模式下还可看 `reasoning_tokens`

跑通后可按 [`examples/api/`](../examples/api/) 依次练习流式、工具调用、思考模式与重试。

---

## 3. 参数说明

| 参数 | 类型 | 说明 |
|:---|:---|:---|
| `model` | string | 模型 ID，通常为 `hy3` |
| `messages` | array | 对话历史：`system`（可选）→ `user` → `assistant` → …，且以 `user`（或 tool 回填轮）收尾 |
| `temperature` | float | 采样温度，推荐 `0.9`；范围约 `[0, 2]` |
| `top_p` | float | 核采样，推荐 `1.0` |
| `max_tokens` | int | 最大生成 token 数（含思考内容占用）；过小可能导致 `finish_reason=length` |
| `stop` | string / array | 遇到这些字符串时停止生成 |
| `stream` | bool | `true` 时以 SSE 逐 chunk 返回 |
| `stream_options` | object | 如 `{"include_usage": true}`，在最后一个 chunk 附带 `usage` |
| `tools` | array | OpenAI Function Calling 工具定义列表 |
| `tool_choice` | string / object | `auto` / `none` / 强制指定某工具 |
| `response_format` | object | 结构化输出，如 `json_schema` |
| **思考模式** | 见下表 | 控制是否输出思维链及深度 |

### 思考模式开关

| 接入方式 | 如何开关 / 调深度 | 响应字段 |
|:---|:---|:---|
| TokenHub | `thinking: {"type": "enabled"}` 开启深度思考 | `message.reasoning_content` + `message.content` |
| TokenHub | `reasoning_effort`: `"low"`（默认）/ `"high"` | 同上；工具场景下 `low` 可能被映射为 `high` |
| 本地 vLLM / SGLang | `extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"\|"low"\|"high"}}` | 依赖 `--reasoning-parser`；`no_think` 为直接回答 |

Python（TokenHub）示例：

```python
# 开启思考（二选一）
resp = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "证明：根号 2 是无理数。"}],
    extra_body={"reasoning_effort": "high"},  # 或 {"thinking": {"type": "enabled"}}
)
msg = resp.choices[0].message
print("思考:", getattr(msg, "reasoning_content", None))
print("答案:", msg.content)
```

本地部署示例：

```python
resp = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "1+1=?"}],
    temperature=0.9,
    top_p=1.0,
    extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}},
)
```

> 多轮 / 工具循环时：若上一轮返回了 `reasoning_content`，回填 `assistant` 消息时建议一并带上，避免思维链断裂。详见 example `04_tool_calling`、`05_reasoning_mode`。

---

## 4. 半小时上手路径

| 时间 | 目标 | 示例 |
|:---|:---|:---|
| 0–5 min | 单轮调用跑通 | [`01_basic_chat`](../examples/api/01_basic_chat/) |
| 5–10 min | 流式 SSE 与 chunk 解析 | [`02_streaming`](../examples/api/02_streaming/) |
| 10–15 min | 非流式 vs 流式时延对比 | [`03_latency_compare`](../examples/api/03_latency_compare/) |
| 15–22 min | 工具调用 + 多轮循环 | [`04_tool_calling`](../examples/api/04_tool_calling/) |
| 22–27 min | 思考开 / 关对比 | [`05_reasoning_mode`](../examples/api/05_reasoning_mode/) |
| 27–30 min | 超时 / 429 / 网络重试 | [`06_error_handling`](../examples/api/06_error_handling/) |

每个示例目录均包含：`README.md`（完整请求 / 响应解析 / 示例输出）+ `.py` + `.ipynb`。

---

## 5. 常见报错排查

| HTTP / Code | 现象 | 排查 |
|:---|:---|:---|
| `401` / `401001`~`401004` | 未鉴权、Key 无效 / 过期 / 禁用 | 检查 `Authorization: Bearer ...`；到控制台核对 Key |
| `403` / `403002` | Key 无权访问该模型 | API Key 管理页扩大模型范围 |
| `403` / `403005` | IP 不在白名单 | 放行当前出口 IP |
| `400` / `400002` | 参数缺失或非法 | 检查 `model`、`messages` 等必填字段 |
| `400` / `400003` | 输入过长 | 缩短历史或截断上下文 |
| `400` / `400004` | 模型不存在 | 确认 `model` 为 `hy3`（或控制台服务 ID） |
| `429` / `42900x` | 限流 | 按 `Retry-After` 指数退避；见 example 06 |
| `451` / `451001` | 内容安全拦截 | 调整输入 / 输出措辞 |
| `502` / `503` / `504` | 上游异常 / 不可用 / 超时 | 重试；仍失败则带 `request_id` 提工单 |
| 连接失败 / DNS | 网络或 Base URL 错误 | 区分中国站 / 国际站 / 本地端口；检查代理与防火墙 |
| SDK `AttributeError` on `reasoning_content` | 字段非标准 OpenAI 类型 | 使用 `getattr(msg, "reasoning_content", None)` 或读 `model_extra` |
| 本地无 tool / reasoning | 服务未开 parser | vLLM 需 `--tool-call-parser hy_v3 --reasoning-parser hy_v3 --enable-auto-tool-choice` |

错误体一般形如：

```json
{
  "error": {
    "message": "...",
    "message_zh": "...",
    "code": "401002",
    "type": "gateway_error",
    "request_id": "..."
  }
}
```

提工单时务必附上 **`request_id`**、大致时间、`model` 与完整错误 JSON。

---

## 6. 本地部署（可选）

若自建推理服务，请先按仓库根目录 [README](../README_CN.md#推理和部署) 用 vLLM 或 SGLang 拉起 OpenAI 兼容端点，再将 `HY3_BASE_URL` 指向本地。云端 TokenHub 与本地 API 形状一致，examples 通过环境变量即可切换。

---

## 7. 参考链接

- 本仓库示例：[`examples/api/`](../examples/api/)
- [Hy API Guide（国际站文档）](https://intl.cloud.tencent.com/document/product/1300/80695)
- [混元调用指南（中国站）](https://cloud.tencent.com/document/product/1823/132252)
- [API 错误码说明](https://cloud.tencent.com/document/product/1823/131595)
- [vLLM Hy3 recipe](https://recipes.vllm.ai/tencent/Hy3) · [SGLang cookbook](https://lmsysorg.mintlify.app/cookbook/autoregressive/Tencent/Hy3)
