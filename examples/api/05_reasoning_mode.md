# 05 深度思考：开关与推理强度

代码：[05_reasoning_mode.py](05_reasoning_mode.py)

## 运行

```bash
python examples/api/05_reasoning_mode.py
python examples/api/05_reasoning_mode.py --demo
```

## 完整请求

直接回答：

```python
client.chat.completions.create(
    model=config.model,
    messages=messages,
    max_tokens=512,
    extra_body={"thinking": {"type": "disabled"}},
)
```

深度思考：

```python
client.chat.completions.create(
    model=config.model,
    messages=messages,
    max_tokens=2048,
    extra_body={
        "thinking": {"type": "enabled"},
        "reasoning_effort": "high",
    },
)
```

## 完整解析

`reasoning_content` 是 TokenHub 扩展字段，OpenAI SDK 版本可能未把它声明为固定属性：

```python
data = response.model_dump(exclude_none=True)
message = data["choices"][0]["message"]
parsed = {
    "answer": message.get("content", ""),
    "reasoning_content": message.get("reasoning_content"),
    "reasoning_tokens": (
        (data.get("usage") or {})
        .get("completion_tokens_details", {})
        .get("reasoning_tokens")
    ),
    "usage": data.get("usage"),
}
```

## 示例输出

```json
{
  "thinking_disabled": {
    "answer": "建议先校验通道与像素标定，再进行分割和逐细胞统计。",
    "reasoning_content": null,
    "reasoning_tokens": null
  },
  "thinking_enabled_high": {
    "answer": "建议先校验通道与像素标定，再进行分割和逐细胞统计。",
    "reasoning_content": "先识别任务依赖：数据校验是后续定量结果可信的前提。",
    "reasoning_tokens": 28
  }
}
```

该内容来自离线夹具。真实推理内容、token 与延迟会变化；生产日志是否保存
`reasoning_content` 应服从隐私和数据留存策略。
