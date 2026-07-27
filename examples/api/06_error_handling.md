# 06 · Error handling & retry（错误处理与退避）

[返回索引](./README.md) · [查看脚本](./06_error_handling.py)

## 完整请求

```python
{
    "model": config.model,
    "messages": [{"role": "user", "content": "请用一句话解释指数退避。"}],
    "temperature": 0.9,
    "top_p": 1.0,
    "max_tokens": 256,
    "extra_body": reasoning_extra_body(config, enabled=False),
}
```

本例把 SDK 的 `max_retries` 设为 0，再由 `call_with_retry` 统一控制重试，避免 SDK 与业务代码的重试次数相乘。

## 错误解析与重试决策

| 异常 | 是否重试 | 原因 |
|---|---|---|
| `APITimeoutError` | 是 | 短暂网络/服务延迟可能恢复 |
| `APIConnectionError` | 是 | DNS、TLS 或连接短暂失败可能恢复 |
| `RateLimitError` / HTTP 429 | 是 | 遵守 `Retry-After`，否则指数退避 |
| `InternalServerError` / HTTP 5xx | 是 | 服务端瞬时错误 |
| HTTP 400/401/403/404 | 否 | 参数、权限或路径错误，重试不会修复 |

无 `Retry-After` 时，第 n 次失败等待：

```text
min(max_delay, base_delay × 2^(n-1)) + [0, 1) 秒随机抖动
```

总尝试次数固定为 5，单次等待不超过 30 秒。函数只包裹一次 Chat Completion；不要无条件重试已经产生外部副作用的工具操作。

## 完整响应解析

成功后与基础对话相同，解析 `content`、`reasoning_content`、`tool_calls`、`finish_reason` 和 `usage`。最终失败会把原异常抛给调用方，由上层记录错误类型和脱敏后的 request id；不要记录 API Key、Authorization header 或完整敏感 prompt。

## 运行

```bash
python examples/api/06_error_handling.py
```

## 示例输出

以下为模拟一次 429、一次超时后成功的格式示例：

```text
Attempt 1/5 failed with RateLimitError; retrying in 2.00s.
Attempt 2/5 failed with APITimeoutError; retrying in 2.37s.

Response:
{
  "model": "hy3",
  "content": "指数退避是在连续失败后逐步增加等待时间，以降低对故障服务的压力。",
  "finish_reason": "stop",
  "usage": {"prompt_tokens": 18, "completion_tokens": 30, "total_tokens": 48}
}
```
