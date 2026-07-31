# 06 – Error Handling & Retry（超时 / 限流 / 网络）

演示如何解析 TokenHub 错误体，并对可重试错误做指数退避。

## 运行

```bash
python error_handling.py
```

## 完整请求（正常路径）

```json
{
  "model": "hy3",
  "messages": [{"role": "user", "content": "只回复：pong"}],
  "max_tokens": 16,
  "temperature": 0.0
}
```

错误时 HTTP 非 2xx，body 形如：

```json
{
  "error": {
    "message": "The API Key does not exist or signature verification failed...",
    "message_zh": "API Key 不存在或签名校验失败...",
    "code": "401002",
    "type": "gateway_error",
    "request_id": "..."
  }
}
```

限流 `429` 时 `code` 可能是数字，并带响应头 `Retry-After`（秒）。

## 响应解析 / 重试策略

| 错误 | 是否重试 | 策略 |
|:---|:---|:---|
| 超时 `APITimeoutError` / `504` | 是 | 指数退避 + 全抖动 |
| 连接错误 `APIConnectionError` | 是 | 同上 |
| 限流 `429` / `RateLimitError` | 是 | **优先**使用 `Retry-After`，否则退避 |
| `500` / `502` / `503` | 是 | 有限次重试后告警 |
| `401` / `400` / `403` | **否** | 修 Key / 参数，盲目重试无意义 |

伪代码：

```python
for attempt in range(max_attempts):
    try:
        return client.chat.completions.create(...)
    except Exception as exc:
        if not should_retry(exc) or attempt == max_attempts - 1:
            raise
        time.sleep(backoff_seconds(attempt, retry_after=...))
```

脚本关闭了 SDK 内置 `max_retries`，改由显式 `with_retries` 控制，便于观察日志。

## 示例输出

```text
=== Retry-wrapped happy path ===
content: pong

=== Timeout demonstration (1ms client timeout) ===
[attempt 1/3] error: {"type": "APITimeoutError", ...}
  retrying after 0.31s ...
...
final failure payload: {
  "type": "APITimeoutError",
  "message": "Request timed out."
}

=== Non-retryable 401 (invalid key) ===
should_retry: false
{
  "type": "AuthenticationError",
  "status_code": 401,
  "body": {
    "error": {
      "code": "401002",
      "message_zh": "API Key 不存在或签名校验失败...",
      "request_id": "..."
    }
  }
}
```

生产建议：区分「用户可见错误」与「可恢复错误」；限流时降低并发；工单附带 `request_id`。
