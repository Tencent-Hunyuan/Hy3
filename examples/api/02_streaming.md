# 02 流式输出：逐 chunk 解析

代码：[02_streaming.py](02_streaming.py)

## 运行

```bash
python examples/api/02_streaming.py
python examples/api/02_streaming.py --demo
```

## 完整请求

```python
request = {
    "model": config.model,
    "messages": [{"role": "user", "content": "用一句话说明线粒体的作用。"}],
    "stream": True,
    "stream_options": {"include_usage": True},
    "max_tokens": 256,
    "extra_body": {"thinking": {"type": "disabled"}},
}
stream = client.chat.completions.create(**request)
```

## 完整解析

流式响应可能依次出现角色 chunk、文本 chunk、结束 chunk 和仅携带 usage 的空 choices
尾块，不能假设每个 chunk 都有文本：

```python
parts = []
usage = None
finish_reason = None
for chunk in stream:
    data = chunk.model_dump(exclude_none=True)
    if data.get("usage"):
        usage = data["usage"]
    choices = data.get("choices") or []
    if not choices:
        continue
    delta = choices[0].get("delta") or {}
    if delta.get("content"):
        parts.append(delta["content"])
    finish_reason = choices[0].get("finish_reason") or finish_reason

parsed = {
    "answer": "".join(parts),
    "finish_reason": finish_reason,
    "usage": usage,
}
```

## 示例输出

```text
线粒体是细胞能量代谢的重要枢纽。
```

```json
{
  "answer": "线粒体是细胞能量代谢的重要枢纽。",
  "finish_reason": "stop",
  "usage": {
    "prompt_tokens": 20,
    "completion_tokens": 18,
    "total_tokens": 38
  }
}
```

该输出来自 `--demo`，真实 chunk 边界与 token 数会变化。
