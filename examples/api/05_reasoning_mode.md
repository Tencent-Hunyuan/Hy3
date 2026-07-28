# 05 — Reasoning mode（思考模式开/关）

完整代码：[05_reasoning_mode.py](05_reasoning_mode.py)

## 运行

```bash
python examples/api/05_reasoning_mode.py
```

## 完整请求

TokenHub 关闭思考：

```json
{
  "model": "hy3",
  "messages": [{
    "role": "user",
    "content": "一个水池有两个进水管，单开分别 3 小时和 6 小时注满，同时开启多久注满？"
  }],
  "temperature": 0.9,
  "top_p": 1.0,
  "max_tokens": 1024,
  "thinking": {"type": "disabled"}
}
```

TokenHub 开启高强度思考：

```json
{
  "model": "hy3",
  "messages": [{
    "role": "user",
    "content": "一个水池有两个进水管，单开分别 3 小时和 6 小时注满，同时开启多久注满？"
  }],
  "temperature": 0.9,
  "top_p": 1.0,
  "max_tokens": 1024,
  "thinking": {"type": "enabled"},
  "reasoning_effort": "high"
}
```

自部署服务使用：

```json
{
  "chat_template_kwargs": {"reasoning_effort": "no_think"}
}
```

或：

```json
{
  "chat_template_kwargs": {"reasoning_effort": "high"}
}
```

这些扩展字段通过 OpenAI SDK 的 `extra_body` 发送。示例中的 `_client.reasoning_options()` 根据 `HY3_BASE_URL` 自动选择格式。

## 响应解析

最终答案仍在标准字段：

```python
answer = response.choices[0].message.content
```

部分引擎还会返回扩展字段：

```python
message = response.choices[0].message
reasoning = getattr(message, "reasoning_content", None)
if reasoning is None:
    reasoning = (message.model_extra or {}).get("reasoning_content")
```

客户端必须允许 `reasoning_content` 缺失。是否返回思考文本取决于服务端版本、推理 parser 和平台策略；不应以此作为判断思考模式是否生效的唯一依据。

## 示例输出

```text
=== disabled/no_think ===
elapsed: 1.284s
reasoning characters: 0
answer: 两管效率之和为 1/3 + 1/6 = 1/2，因此 2 小时注满。
finish_reason: stop
usage: prompt=38, completion=36, total=74

=== enabled/high ===
elapsed: 2.106s
reasoning characters: 186
reasoning preview: 分别计算两个进水管每小时……
answer: 同时开启时每小时注入水池的 1/2，所以需要 2 小时。
finish_reason: stop
usage: prompt=38, completion=124, total=162
```

耗时和 token 数仅为示意。深度思考通常需要为 `max_tokens` 和超时预留更大空间。
