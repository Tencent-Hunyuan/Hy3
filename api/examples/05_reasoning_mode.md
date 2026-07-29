# 05 Reasoning Mode：思考模式开关对比

源码：[05_reasoning_mode.py](05_reasoning_mode.py)

## 运行

```bash
python api/examples/05_reasoning_mode.py
```

## 完整请求

TokenHub / Hy Token Plan：

```python
response = client.chat.completions.create(
    model=settings.model,
    messages=[{"role": "user", "content": prompt}],
    temperature=0.9,
    top_p=1.0,
    max_tokens=16000,
    extra_body={"reasoning_effort": "high"},
)
```

自托管服务：

```python
extra_body={
    "chat_template_kwargs": {
        "reasoning_effort": "high"
    }
}
```

脚本依次发起 `no_think`、`low` 和 `high` 三次独立请求。

## 响应解析

```python
message = response.choices[0].message
reasoning = getattr(message, "reasoning_content", None)
answer = message.content
finish_reason = response.choices[0].finish_reason
```

不要把内部 reasoning 当作最终回答；面向用户展示时通常只展示 `content`。思考与最终回答共享 `max_tokens`，复杂任务额度过小可能导致空回复或截断。

## 示例输出

以下为格式示例：

```json
[
  {
    "effort": "no_think",
    "reasoning_content": null,
    "content": "需要 7.5 小时。",
    "finish_reason": "stop"
  },
  {
    "effort": "high",
    "reasoning_content": "净注水速度为 1/3 - 1/5 = 2/15……",
    "content": "同时打开后需要 7.5 小时注满。",
    "finish_reason": "stop"
  }
]
```
