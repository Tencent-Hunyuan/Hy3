# Hy3 托管 API：5 分钟快速开始

本指南面向第一次调用 Hy3 的开发者。第 1 至 4 节可在约 5 分钟内完成；随后依次运行
六个示例，可在半小时内覆盖多轮对话、流式输出、工具调用、深度思考和错误重试。

> 本文使用腾讯云 TokenHub 托管 API，不涉及训练、微调或本地部署。仓库根目录
> README 中的 vLLM/SGLang 配置属于本地部署路径，二者不要混用。

## 1. 接口、Key 与模型

1. 在 [TokenHub API Key 管理](https://cloud.tencent.com/document/product/1823/130090)
   创建 Key，并确认 Key 有权访问 Hy3。
2. Key、服务和 Base URL 必须属于同一站点及地域，不支持跨地域调用。
3. 平台默认 Hy3 服务 ID 为 `hy3`；自定义在线推理服务应使用控制台显示的
   `ep-xxxxxxxx`，也可通过 `GET /v1/models` 查询。

| 地域 | `HY3_BASE_URL` | 调度范围 |
|---|---|---|
| 广州 | `https://tokenhub.tencentmaas.com/v1` | 中国大陆 |
| 新加坡 | `https://tokenhub-intl.tencentmaas.com/v1` | 全球 |

```bash
export HY3_API_KEY='从控制台复制的 Key'
export HY3_BASE_URL='https://tokenhub.tencentmaas.com/v1'
export HY3_MODEL='hy3'
```

不要把 Key 写进源码、截图、日志或 Git。仓库已忽略 `.env`，`.env.example` 只能保留占位符。

先确认服务可用：

```bash
curl "$HY3_BASE_URL/models" \
  -H "Authorization: Bearer $HY3_API_KEY"
```

返回的 `data[].id` 中应包含 `hy3`，且 `status` 为 `online`。

## 2. 第一次 curl 调用

```bash
curl "$HY3_BASE_URL/chat/completions" \
  -H "Authorization: Bearer $HY3_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "hy3",
    "messages": [
      {"role": "user", "content": "用一句话解释什么是 API。"}
    ],
    "temperature": 0.2,
    "max_tokens": 256,
    "thinking": {"type": "disabled"}
  }'
```

成功响应的核心结构如下。生产代码至少应检查 `choices`、`finish_reason` 和 `usage`：

```json
{
  "object": "chat.completion",
  "model": "hy3",
  "choices": [
    {
      "index": 0,
      "message": {"role": "assistant", "content": "……"},
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 18,
    "completion_tokens": 22,
    "total_tokens": 40
  }
}
```

`id`、时间、token 数和模型文本每次可能不同，示例中不应据此编写断言。

## 3. OpenAI Python SDK

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r examples/api/requirements.txt
python examples/api/01_basic_chat.py
```

最小 Python 调用：

```python
import os
from openai import OpenAI

client = OpenAI(
    api_key=os.environ["HY3_API_KEY"],
    base_url=os.getenv("HY3_BASE_URL", "https://tokenhub.tencentmaas.com/v1"),
)
response = client.chat.completions.create(
    model=os.getenv("HY3_MODEL", "hy3"),
    messages=[{"role": "user", "content": "用一句话解释什么是 API。"}],
    max_tokens=256,
    extra_body={"thinking": {"type": "disabled"}},
)

choice = response.choices[0]
print(choice.message.content)
print("finish_reason:", choice.finish_reason)
print("usage:", response.usage)
```

没有 Key 时，可以先验证所有解析路径：

```bash
python examples/api/01_basic_chat.py --demo
pytest -q examples/api/tests
```

`--demo` 只读取脱敏夹具，不访问网络，也不代表 Hy3 实测结果。

## 4. 常用参数

| 参数 | 作用与建议 |
|---|---|
| `temperature` | `[0, 2]`，越高越随机；稳定抽取可从 `0.1~0.3` 起步。 |
| `top_p` | `[0, 1]` 的核采样阈值；通常与 `temperature` 二选一调整。 |
| `max_tokens` | 限制最大输出；思考 token 与最终回答共享额度。 |
| `stop` | 字符串或最多 4 个字符串；命中后停止且不返回停止串。 |
| `stream` | `true` 时逐 chunk 返回；首个 chunk 未必含文本。 |
| `stream_options` | `{"include_usage": true}` 可让流式尾块携带 usage。 |
| `tools` | OpenAI Function Calling 定义；模型只提出调用，程序负责执行。 |
| `tool_choice` | `none`、`auto`、`required`，也可强制指定函数。 |
| `parallel_tool_calls` | 调试时可设 `false`，让工具串行执行。 |
| `thinking` | `{"type":"enabled"}` 或 `{"type":"disabled"}`；Hy3 默认关闭。 |
| `reasoning_effort` | 思考模式下使用 `low`、`medium`、`high`；Hy3 默认 `low`。 |

OpenAI SDK 未直接声明的 TokenHub 扩展参数通过 `extra_body` 传入：

```python
extra_body={
    "thinking": {"type": "enabled"},
    "reasoning_effort": "high",
}
```

复杂问题开启思考后，应同时增大 `max_tokens` 和客户端超时。不要只追求最高
`reasoning_effort`，应在代表性任务上比较正确率、延迟和 token 消耗。

## 5. 速率限制与重试

TokenHub 的 RPM、TPM、TPD 和并发额度由模型、套餐和 API Key 配置决定，因此本文不写
一个会过期的固定数字，请以控制台当前配额为准。

- `400/401/402/403/413/451`：请求、鉴权、余额、权限、体积或内容问题，修正后再请求，
  不应盲目重试。
- `429`：降低并发与 token 速率；优先遵守响应中的 `Retry-After`。
- `500/502/503/504`、连接失败、超时：可以有限指数退避并加入 jitter。
- 必须限制尝试次数和总等待预算，防止后台任务无限挂起。

`examples/api/06_error_handling_retry.py` 关闭 SDK 隐式重试并显式展示上述策略。

## 6. 常见错误

| 现象或错误码 | 排查方法 |
|---|---|
| HTTP 401 / `401002` | Key 错误、过期或禁用；检查环境变量和控制台状态。 |
| `400004` / `401006` | 模型或服务 ID 不存在；查询 `/v1/models` 或在线推理服务。 |
| HTTP 402 | 免费额度耗尽且未开启后付费，或账号余额不足。 |
| HTTP 403 | 检查模型权限、套餐状态、IP 白名单和工具订阅。 |
| `429002` / `429003` / `429005` | 分别降低 RPM、TPM 或并发。 |
| `429006` | 上游容量繁忙；有限退避后再试。 |
| `finish_reason=length` | 增大 `max_tokens`、缩短输入或降低推理强度。 |
| 流式没有 usage | 设置 `stream_options={"include_usage": true}` 并读取尾块。 |
| 工具循环重复 | 限制最大轮数，校验参数，并把 assistant/tool 消息按原顺序回填。 |

## 7. 六个示例

| 示例 | 能力 | 文档 |
|---|---|---|
| `01_basic_chat.py` | 单轮、多轮与 usage 解析 | [01_basic_chat.md](examples/api/01_basic_chat.md) |
| `02_streaming.py` | 逐 chunk 拼接与尾块 usage | [02_streaming.md](examples/api/02_streaming.md) |
| `03_latency_compare.py` | 首 token 与总耗时 | [03_latency_compare.md](examples/api/03_latency_compare.md) |
| `04_tool_calling.py` | 参数校验、执行与多轮工具循环 | [04_tool_calling.md](examples/api/04_tool_calling.md) |
| `05_reasoning_mode.py` | 思考开关与推理深度 | [05_reasoning_mode.md](examples/api/05_reasoning_mode.md) |
| `06_error_handling_retry.py` | 超时、限流与有限退避 | [06_error_handling_retry.md](examples/api/06_error_handling_retry.md) |

## 官方资料

- [TokenHub API 使用说明](https://cloud.tencent.com/document/product/1823/130078)
- [语言模型调用概览](https://cloud.tencent.com/document/product/1823/130079)
- [深度思考](https://cloud.tencent.com/document/product/1823/131208)
- [API 错误码](https://cloud.tencent.com/document/product/1823/131595)

本文中的离线输出来自仓库夹具。合并前的真实 API 验证应记录日期、地域、模型 ID 与
脚本版本，同时删除 Key、请求 ID 和账号信息。
