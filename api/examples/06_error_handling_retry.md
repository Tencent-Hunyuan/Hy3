# 06 Error Handling & Retry：错误分类与指数退避

源码：[06_error_handling_retry.py](06_error_handling_retry.py)

## 运行

```bash
python api/examples/06_error_handling_retry.py
```

## 完整请求

每次尝试执行同一完整请求：

```python
def operation():
    return client.chat.completions.create(
        model=settings.model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.9,
        top_p=1.0,
        max_tokens=2048,
    )

response = call_with_retry(
    operation,
    max_attempts=4,
    base_delay=1.0,
    max_delay=8.0,
)
```

## 响应解析

成功时解析 `message.content` 和 `finish_reason`。失败时从异常的 `status_code` 或 `response.status_code` 读取 HTTP 状态：

- 重试：网络连接错误、超时、408、429、500–599。
- 不重试：400、401、403、配额耗尽等需要修改请求或账户状态的问题。

第 N 次失败后的等待时间为：

```text
min(base_delay × 2^(N-1) + random_jitter, max_delay)
```

达到最大次数后抛出最后一个原始异常，便于上层记录请求上下文。

## 示例输出

以下为格式示例：

```json
{
  "result": {
    "content": "Hy3 是面向推理和智能体任务的高效 MoE 模型。",
    "finish_reason": "stop"
  },
  "retry_events": [
    {
      "attempt": 1,
      "delay_seconds": 1.24,
      "error_type": "RateLimitError",
      "status_code": 429
    }
  ]
}
```
