"""
06_error_handling_retry.py — Hy3 API 错误处理与重试示例

演示内容:
  1. 超时处理 (Timeout)
  2. 限流处理 (Rate Limit)
  3. 网络错误重试: 带指数退避 (Exponential Backoff)
  4. 通用重试装饰器

运行方式:
  export OPENROUTER_API_KEY="sk-or-..."
  python 06_error_handling_retry.py
"""

import os
import time
import random
from openai import OpenAI, APITimeoutError, RateLimitError, InternalServerError, APIConnectionError
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
    timeout=30.0,
    max_retries=0,
)

MODEL = "tencent/hy3"


def retry_with_backoff(max_retries=3, base_delay=1.0, max_delay=60.0, backoff_factor=2.0,
                       retryable_exceptions=(APITimeoutError, RateLimitError, InternalServerError, APIConnectionError)):
    def decorator(func):
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except retryable_exceptions as e:
                    last_exception = e
                    if attempt < max_retries:
                        delay = min(base_delay * (backoff_factor ** attempt), max_delay)
                        jitter = random.uniform(0, 0.1 * delay)
                        print(f"  ⚠️ 失败 ({type(e).__name__}), {delay+jitter:.1f}s 后重试 ({attempt+1}/{max_retries})")
                        time.sleep(delay + jitter)
                    else:
                        print(f"  ❌ 已达最大重试次数")
            raise last_exception
        return wrapper
    return decorator


@retry_with_backoff(max_retries=3, base_delay=1.0)
def chat_with_retry(messages, **kwargs):
    return client.chat.completions.create(
        model=MODEL, messages=messages,
        temperature=kwargs.get("temperature", 0.7),
        max_tokens=kwargs.get("max_tokens", 256),
    )


def test_normal_request():
    print("=" * 60)
    print("[正常请求]")
    response = chat_with_retry(messages=[{"role": "user", "content": "你好！"}])
    print(f"\n🟢 回复: {response.choices[0].message.content}")


def test_timeout_handling():
    print("=" * 60)
    print("[超时处理]")
    timeout_client = OpenAI(api_key=os.getenv("OPENROUTER_API_KEY"), base_url="https://openrouter.ai/api/v1", timeout=0.001, max_retries=0)
    try:
        timeout_client.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": "你好"}], max_tokens=10)
    except APITimeoutError:
        print("  ⚠️ 超时错误已捕获，可通过增加 timeout 值解决")
    except Exception as e:
        print(f"  ⚠️ 网络错误: {type(e).__name__}")


def test_retry_mechanism():
    print("=" * 60)
    print("[错误类型分类]")
    print("""
可重试: APITimeoutError, RateLimitError, InternalServerError, APIConnectionError
不可重试: AuthenticationError, BadRequestError, PermissionDeniedError
""")
    bad_client = OpenAI(api_key="sk-or-invalid", base_url="https://openrouter.ai/api/v1", timeout=10, max_retries=0)
    try:
        bad_client.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": "你好"}])
    except Exception as e:
        print(f"  ⚠️ 认证错误不重试: {type(e).__name__}")


def main():
    test_normal_request()
    print()
    test_timeout_handling()
    print()
    test_retry_mechanism()


if __name__ == "__main__":
    main()
