# 02 · Streaming（流式请求与逐 chunk 解析）

[返回索引](./README.md) · [查看脚本](./02_streaming.py)

## 完整请求

```python
{
    "model": config.model,
    "messages": [
        {"role": "user", "content": "请用三句话解释什么是 MoE 模型。"}
    ],
    "temperature": 0.9,
    "top_p": 1.0,
    "max_tokens": 512,
    "stream": True,
    "stream_options": {"include_usage": True},
    "extra_body": reasoning_extra_body(config, enabled=False),
}
```

`stream_options.include_usage` 会请求服务在结尾追加 usage chunk，但兼容服务不一定实现该可选能力。

## 完整响应解析

流式返回是多个 `chat.completion.chunk`。不能假设每个 chunk 都有 `choices[0]` 或 `delta.content`：

```json
{"choices":[{"delta":{"role":"assistant","content":""},"finish_reason":null}]}
{"choices":[{"delta":{"content":"MoE"},"finish_reason":null}]}
{"choices":[{"delta":{"content":" 是混合专家模型。"},"finish_reason":null}]}
{"choices":[{"delta":{},"finish_reason":"stop"}]}
{"choices":[],"usage":{"prompt_tokens":20,"completion_tokens":30,"total_tokens":50}}
```

`StreamAccumulator` 会分别拼接：

- `delta.content` → 最终正文；
- `delta.reasoning_content` → 可选思考过程；
- `delta.tool_calls[index]` → 可能被拆开的 id、函数名和 JSON 参数；
- `finish_reason` 和最后的 `usage`。

脚本只把 `content` 实时显示给用户，结束后打印全部规范化字段。

## 运行

```bash
python examples/api/02_streaming.py
```

## 示例输出

以下是结构示例：

```text
Content: MoE 是“混合专家”架构。路由器会为每个 token 选择少量专家计算。
它在扩大总参数量的同时控制单次推理计算量。

Parsed stream:
{
  "content": "MoE 是“混合专家”架构。...",
  "reasoning_content": "",
  "finish_reason": "stop",
  "usage": {"prompt_tokens": 20, "completion_tokens": 44, "total_tokens": 64},
  "tool_calls": []
}
```
