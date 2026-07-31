# Example 02：Streaming（流式请求 + 逐 chunk 解析）

> 来源：[TokenHub 官方文档](https://cloud.tencent.com/document/product/1823/132252)

---

## 说明

设置 `stream: true` 即可启用流式输出，响应以 SSE（Server-Sent Events）格式按 token 增量返回。如需在最后一个 chunk 拿到完整 usage 统计，请加 `stream_options: {"include_usage": true}`。

---

## cURL

```bash
curl -X POST 'https://tokenhub.tencentmaas.com/v1/chat/completions' \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer YOUR_API_KEY' \
  -d '{
    "model": "hy3",
    "messages": [
      {"role": "user", "content": "你好"}
    ],
    "stream": true,
    "stream_options": {"include_usage": true}
  }'
```

### 响应示例（SSE 片段）

```
data: {"id": "REPLACED_ID", "object": "chat.completion.chunk", "created": 1779958293, "model": "hy3", "choices": [{"index": 0, "delta": {"role": "assistant"}}]}

data: {"id": "REPLACED_ID", "object": "chat.completion.chunk", "created": 1779958293, "model": "hy3", "choices": [{"index": 0, "delta": {"content": "你好"}}]}

data: {"id": "REPLACED_ID", "object": "chat.completion.chunk", "created": 1779958293, "model": "hy3", "choices": [{"index": 0, "delta": {"content": "帮你的吗"}}]}

data: {"id": "REPLACED_ID", "object": "chat.completion.chunk", "created": 1779958293, "model": "hy3", "choices": [{"index": 0, "delta": {"content": " 😊"}, "finish_reason": "stop"}]}

data: {"id": "REPLACED_ID", "object": "chat.completion.chunk", "created": 1779958293, "model": "hy3", "choices": [], "usage": {"prompt_tokens": 16, "completion_tokens": 11, "total_tokens": 27, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}}}

data: [DONE]
```

### 响应解析

| chunk 顺序 | 关键字段 | 含义 |
|-----------|----------|------|
| 第 1 个 | `delta.role: "assistant"` | 宜布“接下来是助手说话” |
| 中间 N 个 | `delta.content: "..."` | 每次新增的文字片段（增量） |
| 倒数第 2 个 | `finish_reason: "stop"` | 模型正常说完 |
| 倒数第 1 个 | `usage: {...}` | token 统计（因加了 stream_options） |
| 最后 | `[DONE]` | SSE 流结束信号 |

关键字段：
- 每个 chunk 的新增文字：`chunk.choices[0].delta.content`
- 结束标志：`finish_reason == "stop"`
- token 统计：最后一个 chunk 的 `usage`

---

## Python

```python
from openai import OpenAI

client = OpenAI(
    api_key="YOUR_API_KEY",
    base_url="https://tokenhub.tencentmaas.com/v1",
)

stream = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "你好"}],
    stream=True,
    stream_options={"include_usage": True},
)
for chunk in stream:
    if chunk.choices and chunk.choices[0].delta.content:
        print(chunk.choices[0].delta.content, end="", flush=True)
    if chunk.usage:
        print("\nusage:", chunk.usage)
```

---

## 示例输出

```
你好！有什么我可以帮你的吗？😊
usage: prompt=16, completion=11, total=27
```
