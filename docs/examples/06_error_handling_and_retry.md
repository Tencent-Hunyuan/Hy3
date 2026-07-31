# Example 06：Error Handling & Retry（超时 / 限流 / 网络错误的重试与退避）

> 错误码来源：[TokenHub API 错误码说明](https://cloud.tencent.com/document/product/1823/131595)
> 重试逻辑为 Python 标准库实现（time / openai 异常类）。

---

## 说明

调用 API 时可能遇到以下错误：

| HTTP 状态码 | 错误码 | 含义 | 处理策略 |
|------------|--------|------|----------|
| 429 | 429001~429006 | 限流（RPM/TPM/并发超限） | 读取 `Retry-After` 响应头，退避后重试 |
| 500 | 500001 | 服务端内部错误 | 指数退避重试 |
| 502 | 502001 | 上游服务异常 | 指数退避重试 |
| 503 | 503001 | 服务暂不可用 | 指数退避重试 |
| 504 | 504001 | 上游响应超时 | 指数退避重试 |
| 401 | 401001~401005 | 认证失败 | **不重试**，检查 API Key |
| 400 | 400001~400006 | 参数错误 | **不重试**，修正请求 |

### 错误响应结构

```json
{
  "error": {
    "message": "<英文错误描述>",
    "message_zh": "<中文错误描述>",
    "code": "<业务错误码>",
    "type": "<错误类型>",
    "request_id": "<请求唯一标识>"
  }
}
```

> 限流（429）场景下，响应携带 `Retry-After` 头（单位：秒），客户端应据此退避。

---

## Python

```python
import time
from openai import OpenAI, APIStatusError, APIConnectionError, APITimeoutError

client = OpenAI(
    api_key="YOUR_API_KEY",
    base_url="https://tokenhub.tencentmaas.com/v1",
)

def chat_with_retry(messages, max_retries=3):
    """带指数退避的 API 调用"""
    for attempt in range(max_retries + 1):
        try:
            response = client.chat.completions.create(
                model="hy3",
                messages=messages,
                temperature=0.9,
            )
            return response.choices[0].message.content

        except APIStatusError as e:
            status = e.status_code

            # 401/400: 不可恢复错误，不重试
            if status in (400, 401, 403):
                print(f"不可恢复错误 ({status}): {e.message}")
                raise

            # 429: 限流，读取 Retry-After
            if status == 429:
                retry_after = e.response.headers.get("Retry-After")
                wait = int(retry_after) if retry_after else 2 ** attempt
                print(f"限流 (429)，等待 {wait}s 后重试...")
                time.sleep(wait)
                continue

            # 5xx: 服务端错误，指数退避
            if status >= 500:
                wait = 2 ** attempt
                print(f"服务端错误 ({status})，等待 {wait}s 后重试...")
                time.sleep(wait)
                continue

            raise

        except (APIConnectionError, APITimeoutError) as e:
            # 网络错误 / 超时
            wait = 2 ** attempt
            print(f"网络错误: {e}，等待 {wait}s 后重试...")
            time.sleep(wait)
            continue

    print("已达最大重试次数，放弃。")
    return None


# 使用
result = chat_with_retry([{"role": "user", "content": "你好"}])
if result:
    print(result)
```

---

## 退避策略说明

| 重试次数 | 等待时间（2^n） |
|----------|----------------|
| 第 1 次 | 1s |
| 第 2 次 | 2s |
| 第 3 次 | 4s |

- 429 限流：优先使用响应头 `Retry-After` 的值
- 5xx / 网络错误：使用指数退避（2^attempt）
- 400 / 401 / 403：立即失败，不重试（重试也不会成功）

---

## 示例输出

```
【正常调用测试】
回答: 你好！有什么我可以帮你的吗？😊
（正常调用直接返回，重试逻辑仅在遇到 429/5xx/网络错误时触发）
```

> 重试场景无法主动触发，需在高并发压测时自然触发 429。
