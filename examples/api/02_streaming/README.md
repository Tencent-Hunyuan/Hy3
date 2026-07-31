# 02 – Streaming（流式请求 + 逐 chunk 解析）

## 运行

```bash
python streaming.py
```

## 完整请求

```json
{
  "model": "hy3",
  "messages": [
    {"role": "user", "content": "用三句话介绍混合专家（MoE）模型。"}
  ],
  "stream": true,
  "stream_options": {"include_usage": true},
  "temperature": 0.9,
  "top_p": 1.0
}
```

SSE 形态（curl 可见）：

```text
data: {"id":"...","object":"chat.completion.chunk","choices":[{"delta":{"role":"assistant"}}]}
data: {"id":"...","object":"chat.completion.chunk","choices":[{"delta":{"content":"混合"}}]}
data: {"id":"...","object":"chat.completion.chunk","choices":[{"delta":{"content":"专家"},"finish_reason":"stop"}]}
data: {"id":"...","object":"chat.completion.chunk","choices":[],"usage":{...}}
data: [DONE]
```

## 响应解析

| 步骤 | 做法 |
|:---|:---|
| 文本增量 | `chunk.choices[0].delta.content`（可能为 `None`） |
| 角色 | 首个 chunk 常带 `delta.role == "assistant"` |
| 结束 | `choice.finish_reason` 非空时本轮结束 |
| Usage | 开启 `include_usage` 后，最后常有一个 `choices=[]` 且带 `usage` 的 chunk |
| 思考增量 | 若开启思考，注意 `delta.reasoning_content`（SDK 上用 `getattr`） |

聚合正文：

```python
parts = []
for chunk in stream:
    if chunk.choices and chunk.choices[0].delta.content:
        parts.append(chunk.choices[0].delta.content)
text = "".join(parts)
```

## 示例输出

```text
=== Chunk parse (delta.content) ===
[role] assistant
混合专家（MoE）模型在每一层只激活部分专家网络，从而在总参数很大时仍控制单次推理算力。
路由网络根据输入选择 top-k 专家，实现稀疏计算。
这类架构常用于在有限算力下扩展模型容量与效果。

=== Aggregated ===
finish_reason: stop
usage: CompletionUsage(prompt_tokens=..., completion_tokens=..., total_tokens=...)
```
