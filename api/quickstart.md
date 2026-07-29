# Hy3 API Quickstart：5 分钟完成第一次调用

本指南面向希望通过 OpenAI 兼容接口调用 Hy3 的开发者。完成“5 分钟快速调用”后，可继续运行六个示例，在约 30 分钟内了解多轮对话、流式输出、时延测量、工具调用、思考模式和错误重试。

## 1. 选择接入方式

Hy3 支持云端托管和自托管服务。不同产品的 Base URL 与 API Key **不能混用**。

| 接入方式 | `HY3_PROVIDER` | Base URL | API Key |
|---|---|---|---|
| TokenHub 按量付费（中国大陆） | `tokenhub` | `https://tokenhub.tencentmaas.com/v1` | TokenHub 控制台生成的 Key |
| TokenHub 按量付费（国际站） | `tokenhub` | `https://tokenhub-intl.tencentmaas.com/v1` | 国际站对应 Key |
| Hy Token Plan | `token_plan` | `https://api.lkeap.cloud.tencent.com/plan/v3` | Token Plan Key，通常以 `sk-tp-` 开头 |
| 自托管 vLLM / SGLang | `self_hosted` | `http://127.0.0.1:8000/v1` | 一般填写 `EMPTY` |

模型名通过 `HY3_MODEL` 设置。正式模型使用 `hy3`；实际可用模型以对应接口的 `GET /models` 结果或控制台为准。

### 速率限制

TokenHub 没有适用于所有账号和套餐的单一固定速率限制数字；限制会随产品、套餐、模型和资源负载变化。发生 HTTP 429 时应降低并发并使用带随机抖动的指数退避。Hy Token Plan 月度额度耗尽属于配额错误，等待额度恢复或升级套餐，盲目重试无法解决。

## 2. 安装与配置

要求 Python 3.10 或更高版本。

```bash
python -m venv .venv
```

Windows PowerShell：

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r api/requirements.txt
Copy-Item api/.env.example api/.env
```

macOS / Linux：

```bash
source .venv/bin/activate
python -m pip install -r api/requirements.txt
cp api/.env.example api/.env
```

编辑 `api/.env`。例如 TokenHub 按量付费：

```dotenv
HY3_PROVIDER=tokenhub
HY3_BASE_URL=https://tokenhub.tencentmaas.com/v1
HY3_API_KEY=replace-with-your-api-key
HY3_MODEL=hy3
HY3_TIMEOUT=60
```

不要提交 `api/.env` 或真实 API Key。

## 3. 用 curl 完成第一次调用

### TokenHub 按量付费

```bash
curl --location "https://tokenhub.tencentmaas.com/v1/chat/completions" \
  --header "Authorization: Bearer $HY3_API_KEY" \
  --header "Content-Type: application/json" \
  --data '{
    "model": "hy3",
    "messages": [
      {"role": "user", "content": "用一句话介绍 Hy3。"}
    ],
    "temperature": 0.9,
    "top_p": 1.0,
    "max_tokens": 2048,
    "stream": false
  }'
```

Hy Token Plan 只需把完整 URL 换成：

```text
https://api.lkeap.cloud.tencent.com/plan/v3/chat/completions
```

自托管服务通常使用：

```text
http://127.0.0.1:8000/v1/chat/completions
```

## 4. 使用 OpenAI Python SDK

```python
import os
from openai import OpenAI

client = OpenAI(
    api_key=os.environ["HY3_API_KEY"],
    base_url=os.environ["HY3_BASE_URL"],
    timeout=60,
)

response = client.chat.completions.create(
    model=os.getenv("HY3_MODEL", "hy3"),
    messages=[
        {"role": "user", "content": "用一句话介绍 Hy3。"},
    ],
    temperature=0.9,
    top_p=1.0,
    max_tokens=2048,
)

choice = response.choices[0]
print(choice.message.content)
print("finish_reason:", choice.finish_reason)
print("usage:", response.usage)
```

运行完整 Basic Chat 示例：

```bash
python api/examples/01_basic_chat.py
```

## 5. 常用参数

| 参数 | 作用 | 建议 |
|---|---|---|
| `temperature` | 控制采样随机性 | Hy3 仓库推荐 `0.9` |
| `top_p` | nucleus sampling 阈值 | Hy3 仓库推荐 `1.0` |
| `max_tokens` | 思考内容与最终回答共享的最大生成额度 | 普通对话可从 2048 开始；复杂思考任务建议至少 16000 |
| `stop` | 遇到指定字符串时停止生成 | 字符串或字符串数组；没有明确需求时不要设置 |
| `tools` | OpenAI Function Calling 工具定义 | 与 `tool_choice="auto"` 配合；工具结果必须带原 `tool_call_id` 回填 |
| `stream` | 是否返回流式 chunk | UI 实时展示时使用 `true` |
| `reasoning_effort` | `no_think`、`low`、`high` | 简单任务使用 `no_think`；复杂推理使用 `high` |

### 思考模式的两种请求结构

TokenHub / Hy Token Plan 使用请求体顶层 `reasoning_effort`。OpenAI SDK 对非标准字段需要通过 `extra_body` 透传：

```python
extra_body={"reasoning_effort": "high"}
```

自托管 Hy3 使用：

```python
extra_body={
    "chat_template_kwargs": {
        "reasoning_effort": "high"
    }
}
```

本仓库的 `reasoning_extra_body()` 会根据 `HY3_PROVIDER` 自动选择正确结构。

## 6. Response 解析

非流式响应至少应检查：

```python
choice = response.choices[0]
content = choice.message.content
reasoning = getattr(choice.message, "reasoning_content", None)
finish_reason = choice.finish_reason
usage = response.usage
```

流式响应中可能出现：

- `choices=[]` 的 usage-only chunk；
- `delta.reasoning_content` 与 `delta.content` 分开到达；
- `finish_reason` 在最后的 choice 中出现；
- 最后一个 chunk 才带 usage。

因此不要假设每个 chunk 都有 `choices[0]` 或 `delta.content`。

工具调用的下一轮必须保留完整 assistant message，尤其是 `reasoning_content` 与 `tool_calls`，再追加：

```python
{
    "role": "tool",
    "tool_call_id": tool_call.id,
    "content": "...序列化后的工具结果..."
}
```

## 7. 六个可运行示例

| 示例 | 文档 | 运行命令 |
|---|---|---|
| 单轮 / 多轮对话 | [01_basic_chat.md](examples/01_basic_chat.md) | `python api/examples/01_basic_chat.py` |
| 流式 chunk 解析 | [02_streaming.md](examples/02_streaming.md) | `python api/examples/02_streaming.py` |
| 非流式 / 流式时延 | [03_latency_comparison.md](examples/03_latency_comparison.md) | `python api/examples/03_latency_comparison.py` |
| 一次调用 / 多轮工具循环 | [04_tool_calling.md](examples/04_tool_calling.md) | `python api/examples/04_tool_calling.py` |
| 思考模式开关对比 | [05_reasoning_mode.md](examples/05_reasoning_mode.md) | `python api/examples/05_reasoning_mode.py` |
| 错误处理与退避重试 | [06_error_handling_retry.md](examples/06_error_handling_retry.md) | `python api/examples/06_error_handling_retry.py` |

## 8. 常见报错排查

| 状态 / 错误 | 常见原因 | 处理方式 | 是否自动重试 |
|---|---|---|---|
| 400 | messages、参数或模型名错误 | 检查请求结构和 `HY3_MODEL` | 否 |
| 401 Unauthorized | Base URL 与 API Key 不匹配，或 Key 无效 | 检查产品入口和 Key | 否 |
| 403 Forbidden | 服务未开通、权限或余额问题 | 前往控制台检查账户状态 | 否 |
| 408 / Timeout | 请求超时 | 增大 `HY3_TIMEOUT`，再有限重试 | 是 |
| 429 | 速率限制 | 降低并发，指数退避并加入随机抖动 | 是 |
| 月度额度耗尽 | Token Plan 当月额度用尽 | 等待额度刷新或升级套餐 | 否 |
| 500–599 | 临时服务端错误 | 有上限地重试；持续失败时保留请求 ID 并反馈 | 是 |
| 空响应或回答截断 | 思考与回答共享的 `max_tokens` 太小 | 复杂任务将 `max_tokens` 提高至至少 16000 | 否 |

`06_error_handling_retry.py` 默认最多尝试 4 次，只重试网络错误、超时、408、429 和 5xx。

## 9. 没有 API Key 时的离线验证

测试不会访问网络，也不会消耗 Token：

```bash
python -m unittest discover -s api/tests -v
python -m compileall api
```

测试覆盖配置解析、provider-specific reasoning、单轮/多轮、流式聚合、TTFT、工具循环和重试分类。离线测试通过只能证明客户端控制逻辑正确；真实云端连通性仍需使用有效 API Key 做 smoke test。

## 官方参考

- [Hy3 GitHub README](https://github.com/Tencent-Hunyuan/Hy3)
- [TokenHub API 使用说明](https://cloud.tencent.com/document/product/1823/130078)
- [TokenHub 混元调用指南](https://cloud.tencent.com/document/product/1823/132252)
- [Token Plan 个人版快速入门](https://cloud.tencent.com/document/product/1823/130119)
