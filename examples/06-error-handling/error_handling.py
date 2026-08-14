"""
Hy3 API Example 06: Error Handling & Retry

This script demonstrates:
  1. Timeout handling with exponential backoff
  2. Rate limit (429) retry with Retry-After header support
  3. Server error (5xx) retry with backoff
  4. Network error recovery (connection errors)
  5. Production-grade RobustHy3Client wrapper

Prerequisites:
  pip install openai
  A valid Hy3 API key. See quickstart.md for setup instructions.
"""

import time
import random
from typing import Any
from openai import (
    OpenAI,
    APIError,
    APITimeoutError,
    APIConnectionError,
)


# =============================================================================
# Production-Grade Robust Client
# =============================================================================

class RobustHy3Client:
    """A Hy3 API client wrapper with automatic retry and error handling.

    Features:
      - Exponential backoff with jitter for timeouts and server errors
      - Retry-After header support for rate limits (429)
      - No retry for client errors (4xx except 429)
      - Configurable max retries and delay caps
    """

    def __init__(
        self,
        base_url: str = "https://tokenhub.tencentmaas.com/v1",
        api_key: str = "YOUR_API_KEY",
        timeout: float = 120.0,
        max_retries: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
    ):
        self.client = OpenAI(
            base_url=base_url,
            api_key=api_key,
            timeout=timeout,
            max_retries=0,  # Disable SDK built-in retry; we handle it
        )
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.timeout = timeout

    def chat(self, **kwargs) -> dict[str, Any]:
        """Send a chat completion request with automatic retry.

        Returns:
            dict with keys:
              - success (bool): whether the request succeeded
              - response: the API response object (if success)
              - error (str): error message (if not success)
              - status_code (int): HTTP status code (if available)
        """
        last_error = None

        for attempt in range(self.max_retries + 1):
            try:
                response = self.client.chat.completions.create(**kwargs)
                return {"success": True, "response": response}

            except APITimeoutError as e:
                last_error = e
                if not self._retry_with_backoff(attempt, "超时"):
                    break

            except APIConnectionError as e:
                last_error = e
                if not self._retry_with_backoff(attempt, "连接错误"):
                    break

            except APIError as e:
                if e.status_code == 429:
                    # Rate limited — use Retry-After header if available
                    retry_after = None
                    try:
                        retry_after = e.response.headers.get("Retry-After")
                    except Exception:
                        pass
                    delay = (
                        float(retry_after)
                        if retry_after
                        else self._backoff_delay(attempt)
                    )
                    print(f"  [429 速率限制] 等待 {delay:.1f}s 后重试...")
                    time.sleep(delay)
                    continue

                elif 500 <= e.status_code < 600:
                    last_error = e
                    if not self._retry_with_backoff(
                        attempt, f"服务器错误 {e.status_code}"
                    ):
                        break

                else:
                    # 4xx client error — do not retry
                    return {
                        "success": False,
                        "error": f"客户端错误 {e.status_code}: {e}",
                        "status_code": e.status_code,
                    }

        return {
            "success": False,
            "error": f"请求失败（已重试 {self.max_retries} 次）: {last_error}",
        }

    def _retry_with_backoff(self, attempt: int, error_type: str) -> bool:
        """Apply exponential backoff and return whether to continue retrying."""
        if attempt >= self.max_retries:
            return False
        delay = self._backoff_delay(attempt)
        print(
            f"  [{error_type}] 第 {attempt + 1}/{self.max_retries} 次重试，"
            f"等待 {delay:.1f}s..."
        )
        time.sleep(delay)
        return True

    def _backoff_delay(self, attempt: int) -> float:
        """Calculate exponential backoff delay with jitter.

        Formula: base_delay * 2^attempt + random_jitter(10%)
        Capped at max_delay.
        """
        delay = self.base_delay * (2 ** attempt)
        # Add jitter (0–10% of delay) to avoid thundering herd
        jitter = random.uniform(0, delay * 0.1)
        return min(delay + jitter, self.max_delay)


# =============================================================================
# Demonstration
# =============================================================================

def print_separator(title: str) -> None:
    """Print a formatted section separator."""
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}")


def demo_normal_request(client: RobustHy3Client) -> None:
    """Demonstrate a normal successful request."""
    print_separator("1. Normal Request (should succeed)")

    result = client.chat(
        model="hy3",
        messages=[{"role": "user", "content": "说一句励志的话。"}],
        temperature=0.9,
    )

    if result["success"]:
        resp = result["response"]
        print(f"  ✅ 请求成功！")
        print(f"  回复: {resp.choices[0].message.content}")
        print(f"  Tokens: {resp.usage.total_tokens}")
    else:
        print(f"  ❌ 请求失败: {result['error']}")


def demo_builtin_retry_handling(client: RobustHy3Client) -> None:
    """Show the retry configuration using a normal request."""
    print_separator("2. Retry Configuration")

    print(f"  最大重试次数:  {client.max_retries}")
    print(f"  基础延迟:      {client.base_delay}s")
    print(f"  最大延迟上限:  {client.max_delay}s")
    print(f"  请求超时:      {client.timeout}s")

    print(f"\n  退避延迟表:")
    for attempt in range(client.max_retries):
        delay = client._backoff_delay(attempt)
        print(f"    第 {attempt + 1} 次重试: ~{delay:.1f}s")


def demo_error_handling_guide() -> None:
    """Print an error handling guide for common scenarios."""
    print_separator("3. Common Error Troubleshooting Guide")

    scenarios = [
        {
            "error": "APIConnectionError / Connection Error",
            "cause": "网络不通或 base_url 不正确",
            "fix": (
                "1. 确认 base_url: https://tokenhub.tencentmaas.com/v1\n"
                "2. 检查网络能否访问外网\n"
                "3. curl https://tokenhub.tencentmaas.com/v1/models 测试连通性"
            ),
        },
        {
            "error": "AuthenticationError: 401 (Unauthorized)",
            "cause": "API Key 无效或未设置",
            "fix": (
                "1. 确认 api_key 正确: OpenAI(api_key='sk-...')\n"
                "2. 检查 API Key 是否过期\n"
                "3. 确认 Authorization header 格式: Bearer YOUR_API_KEY"
            ),
        },
        {
            "error": "APIStatusError: 404 (model not found)",
            "cause": "model 参数拼写错误",
            "fix": "确认 model='hy3'（小写，无多余空格）",
        },
        {
            "error": "APITimeoutError",
            "cause": "请求耗时超过 timeout，尤其是 reasoning_effort='high' 时",
            "fix": (
                "1. 增大 timeout: RobustHy3Client(timeout=300.0)\n"
                "2. 使用流式: stream=True\n"
                "3. 简化 prompt 或使用 no_think 模式"
            ),
        },
        {
            "error": "APIStatusError: 429 (rate limited)",
            "cause": "请求频率过高或超出配额",
            "fix": (
                "1. 客户端自动重试（RobustHy3Client 已内置）\n"
                "2. 降低并发请求数\n"
                "3. 联系管理员提升配额"
            ),
        },
        {
            "error": "APIStatusError: 5xx (server error)",
            "cause": "服务器内部错误",
            "fix": (
                "1. 客户端自动重试\n"
                "2. 稍后重试，短暂等待后请求通常恢复\n"
                "3. 持续出现请联系服务方"
            ),
        },
        {
            "error": "reasoning_content is empty",
            "cause": "使用 no_think 模式或 reasoning_effort 未正确传递",
            "fix": (
                "1. 确认 reasoning_effort 为 'low' 或 'high'\n"
                "2. 确认使用 extra_body={'reasoning_effort': 'high'} 传递参数\n"
                "3. no_think 模式下无推理内容，这是正常行为"
            ),
        },
    ]

    for i, s in enumerate(scenarios, 1):
        print(f"\n  [{i}] {s['error']}")
        print(f"      原因: {s['cause']}")
        print(f"      解决:")
        for line in s["fix"].split("\n"):
            print(f"        {line}")


# =============================================================================
# Main
# =============================================================================

if __name__ == "__main__":
    print("Hy3 API Example 06: Error Handling & Retry")
    print("Client: RobustHy3Client with exponential backoff + jitter")

    # Create the robust client
    client = RobustHy3Client(
        base_url="https://tokenhub.tencentmaas.com/v1",
        api_key="YOUR_API_KEY",
        timeout=120.0,     # 120s timeout (enough for high reasoning mode)
        max_retries=3,     # Retry up to 3 times
        base_delay=1.0,    # Start with 1s delay
        max_delay=60.0,    # Cap at 60s
    )

    demo_normal_request(client)
    demo_builtin_retry_handling(client)
    demo_error_handling_guide()

    print_separator("Done")
    print(
        "The RobustHy3Client class above can be used directly in your "
        "production code.\nJust copy it into your project and use "
        "client.chat() instead of client.chat.completions.create()."
    )
