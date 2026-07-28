# 01 — Basic chat（单轮与多轮）

完整代码：[01_basic_chat.py](01_basic_chat.py)

## 运行

```bash
python examples/api/01_basic_chat.py
```

## 完整请求

单轮请求：

```json
{
  "model": "hy3",
  "messages": [
    {"role": "user", "content": "用一句话解释什么是幂等性。"}
  ],
  "temperature": 0.9,
  "top_p": 1.0,
  "max_tokens": 256
}
```

多轮对话没有隐藏的服务端会话。客户端必须在第二次请求中重新发送之前的消息：

```json
{
  "model": "hy3",
  "messages": [
    {"role": "system", "content": "你是一名简洁的软件工程导师。"},
    {"role": "user", "content": "给变量 retry_count 起一个中文含义。"},
    {"role": "assistant", "content": "retry_count 表示重试次数。"},
    {"role": "user", "content": "再给一个使用这个变量的 Python 条件判断。"}
  ],
  "temperature": 0.9,
  "top_p": 1.0,
  "max_tokens": 256
}
```

## 响应解析

脚本解析并打印：

```python
choice = response.choices[0]
print(choice.message.content)
print(response.id)
print(response.model)
print(choice.finish_reason)
print(response.usage.prompt_tokens)
print(response.usage.completion_tokens)
print(response.usage.total_tokens)
```

典型响应形状：

```json
{
  "id": "chatcmpl-example",
  "object": "chat.completion",
  "model": "hy3",
  "choices": [{
    "index": 0,
    "message": {
      "role": "assistant",
      "content": "retry_count 表示重试次数。"
    },
    "finish_reason": "stop"
  }],
  "usage": {
    "prompt_tokens": 28,
    "completion_tokens": 12,
    "total_tokens": 40
  }
}
```

## 示例输出

以下仅为示意，实际生成内容和 token 数会变化：

```text
=== one turn ===
幂等性是指同一个操作执行一次或多次产生相同的最终效果。

--- response metadata ---
id: chatcmpl-example
model: hy3
finish_reason: stop
usage: prompt=18, completion=24, total=42

=== multi turn ===
if retry_count < 3:
    retry_request()
```
