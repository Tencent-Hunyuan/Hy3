# 06 — Error handling & retry

完整代码：[06_error_handling_retry.py](06_error_handling_retry.py)

## 运行

```bash
python examples/api/06_error_handling_retry.py
```

## 完整请求

```json
{
  "model": "hy3",
  "messages": [
    {"role": "user", "content": "回复：重试示例成功"}
  ],
  "temperature": 0.9,
  "top_p": 1.0,
  "max_tokens": 128
}
```

## 错误分类

脚本只重试可能恢复的错误：

| 异常/状态 | 重试 |
|---|---|
| `APIConnectionError` | 是 |
| `APITimeoutError` | 是 |
| `408`、`409`、`429` | 是 |
| `500`、`502`、`503`、`504` | 是 |
| `400`、`401`、`403`、`404` | 否 |

客户端设置 `max_retries=0`，避免 SDK 内置重试和示例自己的重试叠加。

## 重试与退避

```python
for attempt in range(1, 6):
    try:
        return operation()
    except Exception as exc:
        if not should_retry(exc) or attempt == 5:
            raise
        delay = backoff_seconds(attempt, exc)
        time.sleep(delay)
```

延迟计算规则：

1. 服务返回 `Retry-After` 时优先遵守，最长等待 60 秒。
2. 否则使用 `1, 2, 4, 8, ...` 秒指数退避，单次基础等待最多 30 秒。
3. 增加最多 25% 的随机抖动，减少多个客户端同时重试。
4. 最多尝试 5 次。

HTTP 日期格式和秒数格式的 `Retry-After` 都会被解析。

## 成功响应解析

```python
choice = response.choices[0]
print(choice.message.content)
print(choice.finish_reason)
print(response.id)
print(response.usage)
```

成功响应形状：

```json
{
  "id": "chatcmpl-example",
  "model": "hy3",
  "choices": [{
    "message": {
      "role": "assistant",
      "content": "重试示例成功"
    },
    "finish_reason": "stop"
  }],
  "usage": {
    "prompt_tokens": 12,
    "completion_tokens": 8,
    "total_tokens": 20
  }
}
```

限流错误可能类似：

```json
{
  "error": {
    "type": "gateway_error",
    "code": "rate_limit_exceeded",
    "message": "Too many requests"
  }
}
```

## 示例输出

```text
attempt 1 failed: RateLimitError; request_id=req_example; retrying in 1.13s
attempt 2 failed: APITimeoutError; request_id=None; retrying in 2.31s
重试示例成功

--- response metadata ---
id: chatcmpl-example
model: hy3
finish_reason: stop
usage: prompt=12, completion=8, total=20
```

对于会触发支付、写数据库或调用外部系统的非幂等操作，自动重试前还应加入业务幂等键或去重机制。
