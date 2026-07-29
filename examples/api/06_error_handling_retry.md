# 06 错误处理与有限重试

代码：[06_error_handling_retry.py](06_error_handling_retry.py)

## 运行

```bash
python examples/api/06_error_handling_retry.py
python examples/api/06_error_handling_retry.py --demo
```

## 完整请求

关闭 SDK 隐式重试，便于观察和测试自定义策略：

```python
client = OpenAI(
    api_key=config.api_key,
    base_url=config.base_url,
    timeout=30,
    max_retries=0,
)


def operation():
    return client.chat.completions.create(
        model=config.model,
        messages=[{"role": "user", "content": "只回答：连接正常"}],
        max_tokens=32,
        extra_body={"thinking": {"type": "disabled"}},
    )
```

## 完整重试流程

```python
response = call_with_retry(
    operation,
    max_attempts=4,
    max_total_wait=20,
)
```

`call_with_retry` 的规则：

1. `408/409/429/500/502/503/504`、连接失败和超时可以重试。
2. 其他 HTTP 错误立即抛出。
3. 优先读取 `Retry-After`，否则使用指数退避加 jitter。
4. 达到最大次数或总等待预算立即停止。

## 示例输出

```json
{
  "attempts": 3,
  "retry_log": [
    {
      "failed_attempt": 1,
      "status_code": 429,
      "error_type": "DemoRateLimitError",
      "next_delay_seconds": 0.532
    },
    {
      "failed_attempt": 2,
      "status_code": 429,
      "error_type": "DemoRateLimitError",
      "next_delay_seconds": 1.03
    }
  ],
  "answer": "有限退避后请求成功。"
}
```

离线模式不真实等待，因此适合 CI；真实模式会按计算出的秒数休眠。
