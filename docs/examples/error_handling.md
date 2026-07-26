# Example 6 · Error Handling & Retry（超时 / 限流 / 网络错误）

**目标**：用指数退避 + 抖动，稳健处理 `timeout` / `429` / 连接错误，避免一次性失败。

## 完整请求（Python）

```python
import os, time, random
from openai import OpenAI
from openai import (
    APITimeoutError, APIConnectionError, RateLimitError, InternalServerError,
)

client = OpenAI(
    base_url=os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
    api_key=os.getenv("HY3_API_KEY", "EMPTY"),
    timeout=30,                 # 单次超时阈值
    max_retries=0,              # 关闭 SDK 内置重试，自己控制
)
MODEL = os.getenv("HY3_MODEL", "hy3")

def call_with_retry(messages, max_attempts=5):
    for attempt in range(1, max_attempts + 1):
        try:
            return client.chat.completions.create(
                model=MODEL, messages=messages, temperature=0.9,
                extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}},
            )
        except (APITimeoutError, APIConnectionError, InternalServerError) as e:
            # 可重试：超时 / 网络 / 5xx
            wait = min(2 ** attempt, 30) + random.uniform(0, 1)  # 指数退避+抖动
            print(f"[重试 {attempt}/{max_attempts}] {type(e).__name__}，{wait:.1f}s 后重试")
            time.sleep(wait)
        except RateLimitError as e:
            # 限流：用 Retry-After（若有），否则退避更久
            wait = min(2 ** (attempt + 1), 60) + random.uniform(0, 1)
            print(f"[限流 {attempt}/{max_attempts}] 429，{wait:.1f}s 后重试")
            time.sleep(wait)
    raise RuntimeError("超过最大重试次数，调用失败")

resp = call_with_retry([{"role": "user", "content": "你好"}])
print(resp.choices[0].message.content)
```

## 错误类型与策略

| 异常 | HTTP | 策略 |
|---|---|---|
| `APITimeoutError` | 408/无 | 退避后重试 |
| `APIConnectionError` | — | 退避后重试（网络抖动） |
| `RateLimitError` | 429 | 退避更久，尊重 `Retry-After` |
| `InternalServerError` | 5xx | 退避后重试 |

## 示例输出

```text
你好！有什么我可以帮你的吗？😊
```

> 要点：上面是端点健康时的输出（一次成功，无重试）。遇到 `429` 限流或超时，脚本会自动按指数退避重试并打印 `[限流 1/5] 429，x.xs 后重试` / `[重试 2/5] APITimeoutError，...`，直到成功或超出最大尝试次数。指数退避 + 随机抖动可避免「重试风暴」；`max_retries=0` 时由你完全掌控退避节奏。云端高并发务必加这条。
