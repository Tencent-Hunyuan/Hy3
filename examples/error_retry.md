# Error handling and retry

演示超时、网络错误、429 和临时 5xx 的有限重试与指数退避：

```bash
python -m pip install --upgrade openai
python examples/error_retry.py
```

脚本显式设置 `timeout=30` 和 `max_retries=0`，由应用控制最多 4 次请求。它重试 `RateLimitError`、`APITimeoutError`、`APIConnectionError` 和 5xx `APIStatusError`，优先遵循 `Retry-After`，否则使用带随机抖动的指数退避；400、401 等客户端错误立即抛出。

每次成功响应仍按标准结构解析：`response.choices[0].message.content` 是答案，`response.id` 是可记录的请求 ID。示例输出：

```text
429 rate limit; retrying in 1.17s
answer: OK
request_id: chatcmpl-...
```

只对幂等或业务上可安全重复的请求重试；避免记录 API key、完整 prompt 和敏感工具参数。生产系统还应设置总截止时间、监控最终失败率，并处理服务端返回的限流窗口。
