"""
Example 06: Error Handling & Retry — 超时 / 限流 / 网络错误的重试与退避

本示例展示 Hy3 API 调用中的错误处理最佳实践：
1. 常见错误类型及处理方式
2. 指数退避重试策略
3. 超时控制
4. 限流处理（429 错误）
5. 生产级错误处理模式

运行前确保 vLLM/SGLang 服务已启动：
    curl http://127.0.0.1:8000/health

运行：
    python 06_error_handling.py
"""

import json
import random
import time
from typing import Any, Callable, Optional

from openai import (
    APIConnectionError,
    APIError,
    APITimeoutError,
    OpenAI,
    RateLimitError,
)

# ============================================================
# 配置
# ============================================================
BASE_URL = "http://127.0.0.1:8000/v1"
API_KEY = "EMPTY"
MODEL = "hy3"

client = OpenAI(base_url=BASE_URL, api_key=API_KEY)


# ============================================================
# 1. 常见错误类型
# ============================================================
def demonstrate_error_types():
    """
    展示常见的 API 错误类型及其含义。
    """
    print("=" * 70)
    print("1. 常见错误类型")
    print("=" * 70)

    error_types = [
        {
            "name": "APITimeoutError",
            "cause": "请求超时（默认 10 分钟）",
            "scenario": "长文本生成、思考模式、高并发时",
            "solution": "增加 timeout 参数，或使用流式模式",
        },
        {
            "name": "APIConnectionError",
            "cause": "网络连接失败",
            "scenario": "服务未启动、网络不通、DNS 解析失败",
            "solution": "检查服务状态、网络连通性",
        },
        {
            "name": "RateLimitError (429)",
            "cause": "请求频率超过限制",
            "scenario": "高并发调用、未做限流",
            "solution": "实现指数退避重试、降低并发",
        },
        {
            "name": "APIError (400/500)",
            "cause": "请求参数错误或服务端异常",
            "scenario": "参数格式错误、模型不存在、服务内部错误",
            "solution": "检查参数、重试 500 错误",
        },
        {
            "name": "AuthenticationError (401)",
            "cause": "认证失败",
            "scenario": "API Key 无效或过期",
            "solution": "检查 API Key 配置",
        },
    ]

    for err in error_types:
        print(f"\n❌ {err['name']}")
        print(f"   原因: {err['cause']}")
        print(f"   场景: {err['scenario']}")
        print(f"   处理: {err['solution']}")


# ============================================================
# 2. 指数退避重试
# ============================================================
def retry_with_exponential_backoff(
    func: Callable,
    max_retries: int = 5,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    exponential_base: float = 2.0,
    jitter: bool = True,
) -> Any:
    """
    指数退避重试装饰器。

    策略：
    - 第 1 次重试：等待 base_delay 秒
    - 第 2 次重试：等待 base_delay * exponential_base 秒
    - 第 3 次重试：等待 base_delay * exponential_base^2 秒
    - ...直到 max_delay
    - jitter=True 时添加随机抖动，避免雷群效应

    Args:
        func: 要重试的函数
        max_retries: 最大重试次数
        base_delay: 基础延迟（秒）
        max_delay: 最大延迟（秒）
        exponential_base: 指数基数
        jitter: 是否添加随机抖动

    Returns:
        函数返回值

    Raises:
        最后一次重试的异常
    """
    last_exception = None

    for attempt in range(max_retries + 1):
        try:
            return func()
        except (APITimeoutError, APIConnectionError, RateLimitError, APIError) as e:
            last_exception = e

            # 判断是否应该重试
            if isinstance(e, RateLimitError):
                # 限流错误：总是重试
                should_retry = True
                error_type = "RateLimitError"
            elif isinstance(e, (APITimeoutError, APIConnectionError)):
                # 超时/连接错误：重试
                should_retry = True
                error_type = type(e).__name__
            elif isinstance(e, APIError) and e.status_code >= 500:
                # 服务端错误：重试
                should_retry = True
                error_type = f"APIError({e.status_code})"
            else:
                # 客户端错误（4xx）：不重试
                should_retry = False
                error_type = f"APIError({e.status_code})"

            if not should_retry or attempt == max_retries:
                print(f"  ❌ {error_type}: 不再重试 (attempt {attempt + 1}/{max_retries + 1})")
                raise

            # 计算延迟时间
            delay = min(base_delay * (exponential_base ** attempt), max_delay)
            if jitter:
                delay = delay * (0.5 + random.random())

            print(f"  ⚠️  {error_type}: 第 {attempt + 1} 次重试，等待 {delay:.1f}s...")
            time.sleep(delay)

    raise last_exception


# ============================================================
# 3. 带重试的 API 调用封装
# ============================================================
def call_with_retry(
    messages: list,
    max_retries: int = 3,
    timeout: float = 60.0,
    **kwargs,
) -> dict:
    """
    带重试和超时控制的 API 调用封装。

    Args:
        messages: 对话消息
        max_retries: 最大重试次数
        timeout: 超时时间（秒）
        **kwargs: 传递给 chat.completions.create 的其他参数

    Returns:
        dict: 包含 content, usage, latency 等信息
    """
    def _call():
        start = time.time()
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            timeout=timeout,
            **kwargs,
        )
        latency = time.time() - start
        return {
            "content": response.choices[0].message.content,
            "usage": {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            },
            "latency": latency,
        }

    return retry_with_exponential_backoff(_call, max_retries=max_retries)


# ============================================================
# 4. 流式调用的错误处理
# ============================================================
def stream_with_retry(
    messages: list,
    max_retries: int = 3,
    timeout: float = 120.0,
    **kwargs,
) -> dict:
    """
    带重试的流式调用封装。

    流式调用的特殊性：
    - 连接阶段可能失败（可重试）
    - 传输阶段可能中断（需判断是否可恢复）
    """
    def _stream():
        start = time.time()
        first_token_time = None
        content_parts = []

        stream = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            stream=True,
            timeout=timeout,
            **kwargs,
        )

        try:
            for chunk in stream:
                if not chunk.choices:
                    continue
                content = chunk.choices[0].delta.content
                if content:
                    if first_token_time is None:
                        first_token_time = time.time()
                    content_parts.append(content)
        except Exception as e:
            # 流式传输中断
            if content_parts:
                # 已有部分内容，返回已获取的内容
                print(f"  ⚠️  流式传输中断，已获取 {len(content_parts)} 个 chunk")
                return {
                    "content": "".join(content_parts),
                    "partial": True,
                    "latency": time.time() - start,
                    "ttft": (first_token_time - start) if first_token_time else 0,
                }
            raise

        return {
            "content": "".join(content_parts),
            "partial": False,
            "latency": time.time() - start,
            "ttft": (first_token_time - start) if first_token_time else 0,
        }

    return retry_with_exponential_backoff(_stream, max_retries=max_retries)


# ============================================================
# 5. 批量请求的并发控制
# ============================================================
def batch_call_with_rate_limit(
    prompts: list,
    max_concurrent: int = 3,
    delay_between: float = 0.5,
) -> list:
    """
    批量请求时的并发控制和错误处理。

    策略：
    - 限制并发数
    - 请求间添加延迟
    - 单个请求失败不影响其他请求
    """
    print("\n" + "=" * 70)
    print("5. 批量请求的并发控制")
    print("=" * 70)

    results = []
    errors = []

    for i, prompt in enumerate(prompts):
        print(f"\n[{i + 1}/{len(prompts)}] 处理: {prompt[:40]}...")

        try:
            result = call_with_retry(
                messages=[{"role": "user", "content": prompt}],
                max_retries=2,
                timeout=30.0,
            )
            results.append({"index": i, "success": True, "result": result})
            print(f"  ✅ 成功 ({result['latency']:.2f}s)")

        except Exception as e:
            errors.append({"index": i, "error": str(e)})
            results.append({"index": i, "success": False, "error": str(e)})
            print(f"  ❌ 失败: {e}")

        # 请求间延迟
        if i < len(prompts) - 1:
            time.sleep(delay_between)

    # 统计
    success_count = sum(1 for r in results if r["success"])
    print(f"\n[统计] 成功: {success_count}/{len(prompts)}, 失败: {len(errors)}/{len(prompts)}")

    return results


# ============================================================
# 6. 生产级错误处理模式
# ============================================================
class Hy3Client:
    """
    生产级 Hy3 API 客户端，包含完整的错误处理。

    特性：
    - 自动重试（指数退避）
    - 超时控制
    - 限流处理
    - 降级策略
    - 请求日志
    """

    def __init__(
        self,
        base_url: str = BASE_URL,
        api_key: str = API_KEY,
        model: str = MODEL,
        max_retries: int = 3,
        timeout: float = 60.0,
    ):
        self.client = OpenAI(base_url=base_url, api_key=api_key)
        self.model = model
        self.max_retries = max_retries
        self.timeout = timeout
        self.request_count = 0
        self.error_count = 0

    def chat(
        self,
        messages: list,
        stream: bool = False,
        **kwargs,
    ) -> dict:
        """
        发送对话请求，带完整错误处理。
        """
        self.request_count += 1
        request_id = self.request_count

        try:
            result = retry_with_exponential_backoff(
                lambda: self._do_request(messages, stream, **kwargs),
                max_retries=self.max_retries,
            )
            return result

        except RateLimitError as e:
            self.error_count += 1
            print(f"  [Request {request_id}] 限流，建议降低并发或增加延迟")
            raise

        except APITimeoutError as e:
            self.error_count += 1
            print(f"  [Request {request_id}] 超时，建议增加 timeout 或使用流式模式")
            raise

        except APIConnectionError as e:
            self.error_count += 1
            print(f"  [Request {request_id}] 连接失败，请检查服务状态")
            raise

        except APIError as e:
            self.error_count += 1
            print(f"  [Request {request_id}] API 错误: {e.status_code} - {e.message}")
            raise

    def _do_request(self, messages: list, stream: bool, **kwargs) -> dict:
        """执行实际请求。"""
        start = time.time()

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            stream=stream,
            timeout=self.timeout,
            **kwargs,
        )

        if stream:
            content_parts = []
            for chunk in response:
                if chunk.choices and chunk.choices[0].delta.content:
                    content_parts.append(chunk.choices[0].delta.content)
            content = "".join(content_parts)
        else:
            content = response.choices[0].message.content

        return {
            "content": content,
            "latency": time.time() - start,
        }

    def get_stats(self) -> dict:
        """获取请求统计。"""
        return {
            "total_requests": self.request_count,
            "total_errors": self.error_count,
            "error_rate": self.error_count / self.request_count if self.request_count > 0 else 0,
        }


# ============================================================
# 7. 演示
# ============================================================
def demonstrate_error_handling():
    """演示完整的错误处理流程。"""
    print("=" * 70)
    print("演示: 生产级错误处理")
    print("=" * 70)

    # 创建客户端
    hy3 = Hy3Client(max_retries=3, timeout=30.0)

    # 正常调用
    print("\n--- 正常调用 ---")
    try:
        result = hy3.chat(
            messages=[{"role": "user", "content": "你好！"}],
        )
        print(f"  ✅ 成功: {result['content'][:50]}...")
        print(f"  延迟: {result['latency']:.2f}s")
    except Exception as e:
        print(f"  ❌ 失败: {e}")

    # 超时场景（设置极短超时模拟）
    print("\n--- 超时场景（模拟）---")
    try:
        result = hy3.chat(
            messages=[{"role": "user", "content": "写一篇 1000 字的文章"}],
            timeout=0.001,  # 极短超时，模拟超时
        )
    except APITimeoutError:
        print("  ⚠️  预期的超时错误被捕获")

    # 打印统计
    stats = hy3.get_stats()
    print(f"\n[统计] {stats}")


# ============================================================
# 8. 错误处理清单
# ============================================================
def error_handling_checklist():
    """生产环境错误处理清单。"""
    print("\n" + "=" * 70)
    print("生产环境错误处理清单")
    print("=" * 70)

    print("""
✅ 基础设施
  □ 设置合理的 timeout（建议 30-120s）
  □ 实现指数退避重试（建议 3-5 次）
  □ 添加随机抖动避免雷群效应
  □ 区分可重试和不可重试错误

✅ 限流处理
  □ 监控 429 错误
  □ 实现客户端限流（令牌桶/滑动窗口）
  □ 设置合理的并发数
  □ 请求间添加延迟

✅ 超时处理
  □ 长文本使用流式模式
  □ 思考模式设置更长超时
  □ 实现超时后的降级策略

✅ 网络错误
  □ 检查服务健康状态
  □ 实现熔断器模式
  □ 记录错误日志用于排查

✅ 监控告警
  □ 统计请求成功率
  □ 监控延迟分布
  □ 设置错误率告警阈值
  □ 记录重试次数和频率
""")


# ============================================================
# 主函数
# ============================================================
if __name__ == "__main__":
    print("Hy3 API Example 06: Error Handling & Retry")
    print("=" * 70)

    try:
        demonstrate_error_types()

        print("\n" + "=" * 70)
        print("4. 带重试的 API 调用演示")
        print("=" * 70)

        # 正常调用演示
        print("\n--- 正常调用 ---")
        result = call_with_retry(
            messages=[{"role": "user", "content": "用一句话介绍 Python。"}],
            max_retries=3,
        )
        print(f"  ✅ 成功: {result['content'][:80]}...")
        print(f"  延迟: {result['latency']:.2f}s, Tokens: {result['usage']['total_tokens']}")

        # 流式调用演示
        print("\n--- 流式调用 ---")
        result = stream_with_retry(
            messages=[{"role": "user", "content": "用一句话介绍 Go 语言。"}],
            max_retries=3,
        )
        print(f"  ✅ 成功: {result['content'][:80]}...")
        print(f"  延迟: {result['latency']:.2f}s, TTFT: {result['ttft']:.2f}s")

        # 批量调用演示
        batch_prompts = [
            "什么是 Docker？",
            "什么是 Kubernetes？",
            "什么是微服务？",
        ]
        batch_call_with_rate_limit(batch_prompts, max_concurrent=2, delay_between=0.5)

        # 生产级客户端演示
        demonstrate_error_handling()

        # 清单
        error_handling_checklist()

        print("=" * 70)
        print("✅ 所有示例运行完成！")

    except Exception as e:
        print(f"\n❌ 运行出错: {e}")
        print("请确保 vLLM/SGLang 服务已启动: curl http://127.0.0.1:8000/health")
