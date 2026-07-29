# 01 Basic Chat：单轮与多轮对话

源码：[01_basic_chat.py](01_basic_chat.py)

## 运行

```bash
python api/examples/01_basic_chat.py
```

## 完整请求

单轮：

```python
response = client.chat.completions.create(
    model=settings.model,
    messages=[{"role": "user", "content": prompt}],
    temperature=0.9,
    top_p=1.0,
    max_tokens=2048,
)
```

多轮的关键是把第一轮回复加入第二轮 `messages`：

```python
messages = [{"role": "user", "content": first_prompt}]
first = client.chat.completions.create(
    model=settings.model,
    messages=messages,
    temperature=0.9,
    top_p=1.0,
    max_tokens=2048,
)
messages.append({
    "role": "assistant",
    "content": first.choices[0].message.content,
})
messages.append({"role": "user", "content": follow_up})
second = client.chat.completions.create(
    model=settings.model,
    messages=messages,
    temperature=0.9,
    top_p=1.0,
    max_tokens=2048,
)
```

## 响应解析

脚本解析 `message.content`、`finish_reason` 以及 `usage` 中的 prompt、completion 和 total tokens。多轮对话不会由服务端自动保存历史，客户端必须显式回填。

## 示例输出

以下为输出格式示例，不代表本次使用真实 API Key 获得的结果：

```json
{
  "content": "Hy3 是腾讯混元团队开发的高效 MoE 推理与智能体模型。",
  "finish_reason": "stop",
  "usage": {
    "prompt_tokens": 18,
    "completion_tokens": 32,
    "total_tokens": 50
  }
}
```
