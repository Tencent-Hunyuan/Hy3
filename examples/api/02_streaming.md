# 02 — Streaming（流式请求）

完整代码：[02_streaming.py](02_streaming.py)

## 运行

```bash
python examples/api/02_streaming.py
```

## 完整请求

```json
{
  "model": "hy3",
  "messages": [
    {"role": "user", "content": "用三点说明流式 API 的优势。"}
  ],
  "temperature": 0.9,
  "top_p": 1.0,
  "max_tokens": 512,
  "stream": true,
  "stream_options": {"include_usage": true}
}
```

服务通过 Server-Sent Events 返回多个 chunk。chunk 可能仅包含角色、文本增量、结束原因或 usage，不能假定每个 chunk 都有 `choices[0].delta.content`。

```text
data: {"id":"chatcmpl-example","object":"chat.completion.chunk","choices":[{"index":0,"delta":{"role":"assistant","content":""},"finish_reason":null}]}

data: {"id":"chatcmpl-example","object":"chat.completion.chunk","choices":[{"index":0,"delta":{"content":"1."},"finish_reason":null}]}

data: {"id":"chatcmpl-example","object":"chat.completion.chunk","choices":[{"index":0,"delta":{},"finish_reason":"stop"}]}

data: {"id":"chatcmpl-example","object":"chat.completion.chunk","choices":[],"usage":{"prompt_tokens":18,"completion_tokens":60,"total_tokens":78}}

data: [DONE]
```

## 逐 chunk 解析

```python
content_parts = []
finish_reason = None
usage = None

for chunk in stream:
    usage = chunk.usage or usage
    if not chunk.choices:
        continue
    choice = chunk.choices[0]
    text = choice.delta.content or ""
    finish_reason = choice.finish_reason or finish_reason
    if text:
        content_parts.append(text)
        print(text, end="", flush=True)

full_text = "".join(content_parts)
```

脚本同时兼容可选的 `reasoning_content` 字段，并在结束后打印重组结果、`finish_reason` 和 usage。

## 示例输出

```text
=== chunks ===
1. 更快展示首段内容。
2. 改善长回答的交互体验。
3. 客户端可边接收边处理。

=== reconstructed response ===
1. 更快展示首段内容。
2. 改善长回答的交互体验。
3. 客户端可边接收边处理。
reasoning characters: 0
finish_reason: stop
usage: prompt=18, completion=60, total=78
```
