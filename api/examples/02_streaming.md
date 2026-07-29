# 02 Streaming：流式请求与逐 chunk 解析

源码：[02_streaming.py](02_streaming.py)

## 运行

```bash
python api/examples/02_streaming.py
```

## 完整请求

```python
stream = client.chat.completions.create(
    model=settings.model,
    messages=[{"role": "user", "content": prompt}],
    stream=True,
    stream_options={"include_usage": True},
    temperature=0.9,
    top_p=1.0,
    max_tokens=2048,
    extra_body=reasoning_extra_body("no_think", settings.provider),
)
```

## 响应解析

完整解析必须分别处理：

```python
for chunk in stream:
    if chunk.usage:
        usage = chunk.usage
    if not chunk.choices:
        continue
    choice = chunk.choices[0]
    reasoning = getattr(choice.delta, "reasoning_content", None)
    content = getattr(choice.delta, "content", None)
    finish_reason = choice.finish_reason
```

usage-only chunk 可能没有 choices，因此直接访问 `chunk.choices[0]` 会导致异常。

## 示例输出

以下为格式示例：

```text
=== Streaming response ===
人工智能正在从单点工具发展为能够理解上下文并执行复杂任务的系统。

=== Parsed response ===
{
  "reasoning_content": "",
  "content": "人工智能正在从单点工具发展为能够理解上下文并执行复杂任务的系统。",
  "finish_reason": "stop",
  "usage": {"prompt_tokens": 20, "completion_tokens": 35, "total_tokens": 55},
  "chunk_count": 19
}
```
