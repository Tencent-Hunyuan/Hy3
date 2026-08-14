# Example 06: Error Handling & Retry

超时 / 限流 / 网络错误的重试与退避策略。

---

## 覆盖场景

1. **超时处理**：设置合理的超时时间并捕获超时异常
2. **限流重试**：遇到 429 时指数退避（exponential backoff）
3. **服务器错误重试**：5xx 错误自动重试
4. **网络错误恢复**：连接中断的自动重连
5. **健壮的客户端封装**：生产级 retry + backoff 封装

---

## 错误分类

| 错误类型 | 典型场景 | 是否重试 | 策略 |
|:---|:---|:---|:---|
| `APITimeoutError` | 请求超时 | ✅ 是 | 指数退避，最多 3 次 |
| `APIStatusError` (429) | 速率限制 | ✅ 是 | 读取 `Retry-After` 头或指数退避 |
| `APIStatusError` (5xx) | 服务器内部错误 | ✅ 是 | 指数退避，最多 3 次 |
| `APIStatusError` (4xx, 非 429) | 客户端错误（参数错误等） | ❌ 否 | 直接抛出，检查请求参数 |
| `APIConnectionError` | 网络连接失败 | ✅ 是 | 指数退避，最多 3 次 |
| `APIError`（其他） | 未知 API 错误 | ⚠️ 视情况 | 记录日志，最多重试 1 次 |

---

## 基础重试

### 请求

```python
import time
from openai import OpenAI, APIError, APITimeoutError, APIConnectionError

client = OpenAI(
    base_url="https://tokenhub.tencentmaas.com/v1",
    api_key="YOUR_API_KEY",
    timeout=120.0,  # 设置超时（秒）
    max_retries=0,  # 禁用 SDK 内置重试，使用自定义逻辑
)

def chat_with_retry(**kwargs):
    max_retries = 3
    base_delay = 1.0  # 基础延迟（秒）

    for attempt in range(max_retries):
        try:
            return client.chat.completions.create(**kwargs)

        except APITimeoutError:
            if attempt == max_retries - 1:
                raise
            delay = base_delay * (2 ** attempt)
            print(f"[超时] 第 {attempt+1} 次重试，等待 {delay:.1f}s")
            time.sleep(delay)

        except APIError as e:
            if e.status_code == 429:
                # 读取 Retry-After 头（如果有）
                retry_after = e.response.headers.get("Retry-After")
                delay = float(retry_after) if retry_after else base_delay * (2 ** attempt)
                print(f"[限流 429] 等待 {delay:.1f}s")
                time.sleep(delay)
            elif 500 <= e.status_code < 600:
                if attempt == max_retries - 1:
                    raise
                delay = base_delay * (2 ** attempt)
                print(f"[服务器错误 {e.status_code}] 第 {attempt+1} 次重试，等待 {delay:.1f}s")
                time.sleep(delay)
            else:
                raise  # 4xx 错误不重试
```

---

## 生产级封装：RobustHy3Client

```python
class RobustHy3Client:
    """带自动重试和错误处理的 Hy3 客户端封装。"""

    def __init__(
        self,
        base_url: str = "https://tokenhub.tencentmaas.com/v1",
        api_key: str = "YOUR_API_KEY",
        timeout: float = 120.0,
        max_retries: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
    ):
        self.client = OpenAI(base_url=base_url, api_key=api_key, timeout=timeout, max_retries=0)
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay

    def chat(self, **kwargs) -> dict:
        """发送聊天请求（带重试）。返回 (success, response_or_error)"""
        last_error = None
        for attempt in range(self.max_retries + 1):
            try:
                response = self.client.chat.completions.create(**kwargs)
                return {"success": True, "response": response}

            except APITimeoutError as e:
                last_error = e
                if not self._should_retry(attempt, "超时"):
                    break

            except APIConnectionError as e:
                last_error = e
                if not self._should_retry(attempt, "连接错误"):
                    break

            except APIError as e:
                if e.status_code == 429:
                    # Read Retry-After header if available
                    retry_after = e.response.headers.get("Retry-After") if e.response else None
                    delay = float(retry_after) if retry_after else self._backoff_delay(attempt)
                    print(f"[429] 速率限制，等待 {delay:.1f}s...")
                    time.sleep(delay)
                    continue
                elif 500 <= e.status_code < 600:
                    last_error = e
                    if not self._should_retry(attempt, f"服务器错误 {e.status_code}"):
                        break
                else:
                    # 4xx client errors — don't retry
                    return {"success": False, "error": str(e), "status_code": e.status_code}

        return {"success": False, "error": str(last_error)}

    def _should_retry(self, attempt: int, error_type: str) -> bool:
        if attempt >= self.max_retries:
            return False
        delay = self._backoff_delay(attempt)
        print(f"[{error_type}] 第 {attempt+1}/{self.max_retries} 次重试，等待 {delay:.1f}s...")
        time.sleep(delay)
        return True

    def _backoff_delay(self, attempt: int) -> float:
        """指数退避 + 随机抖动（jitter）。"""
        delay = self.base_delay * (2 ** attempt)
        import random
        delay += random.uniform(0, delay * 0.1)  # 添加 10% 随机抖动
        return min(delay, self.max_delay)
```

---

## 示例输出

**正常的重试流程：**

```
[连接错误] 第 1/3 次重试，等待 1.0s...
请求成功！Tokens used: 88
```

**最终失败：**

```
[超时] 第 1/3 次重试，等待 1.0s...
[超时] 第 2/3 次重试，等待 2.0s...
[超时] 第 3/3 次重试，等待 4.0s...
请求最终失败: Request timed out.
请检查:
  1. 确认 base_url 正确: https://tokenhub.tencentmaas.com/v1
  2. 超时设置是否足够: 当前 timeout=5.0s，建议 ≥120s
  3. 复杂查询建议开启流式: stream=True
```

---

## 最佳实践

| 实践 | 说明 |
|:---|:---|
| **设置合理超时** | 非流式建议 ≥120s（考虑 `reasoning_effort="high"` 时可能很长） |
| **指数退避 + jitter** | 避免"惊群效应"（thundering herd），多个客户端同时重试不会踩在同一时刻 |
| **区分错误类型** | 4xx 不重试（如 400 Bad Request 应直接修复请求参数） |
| **遵守 Retry-After** | 429 响应中的 `Retry-After` 头提供了服务器建议的等待时间 |
| **设置最大延迟上限** | 防止退避时间无限增长（建议 `max_delay=60s`） |
| **记录重试日志** | 每次重试记录原因，便于事后排查 |
| **流式请求慎重重试** | 流式请求重试需要重新发起（已消费的 chunk 不能恢复） |
