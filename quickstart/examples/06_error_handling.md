# Example 06: Error Handling & Retry — 超时 / 限流 / 网络错误的重试与退避

## 概述

本示例展示 Hy3 API 调用中的错误处理最佳实践：
- 常见错误类型及处理方式
- 指数退避重试策略
- 超时控制
- 限流处理（429 错误）
- 生产级错误处理模式

## 前置条件

- vLLM/SGLang 服务已启动
- `pip install openai`

## 快速运行

```bash
python examples/06_error_handling.py
```

## 常见错误类型

### 1. APITimeoutError（超时）

**原因**：请求超时（默认 10 分钟）
**场景**：长文本生成、思考模式、高并发时
**处理**：增加 timeout 参数，或使用流式模式

```python
client = OpenAI(
    base_url="http://127.0.0.1:8000/v1",
    api_key="EMPTY",
    timeout=300.0,  # 5 分钟
)
```

### 2. APIConnectionError（连接失败）

**原因**：网络连接失败
**场景**：服务未启动、网络不通、DNS 解析失败
**处理**：检查服务状态、网络连通性

```bash
# 检查服务是否运行
curl http://127.0.0.1:8000/health
```

### 3. RateLimitError（限流，429）

**原因**：请求频率超过限制
**场景**：高并发调用、未做限流
**处理**：实现指数退避重试、降低并发

### 4. APIError（服务端错误，5xx）

**原因**：服务端内部错误
**场景**：GPU 内存不足、模型加载失败
**处理**：重试（5xx 错误通常是临时性的）

### 5. APIError（客户端错误，4xx）

**原因**：请求参数错误
**场景**：参数格式错误、模型不存在
**处理**：检查参数，不重试

## 指数退避重试

### 原理

```
第 1 次重试：等待 1s
第 2 次重试：等待 2s
第 3 次重试：等待 4s
第 4 次重试：等待 8s
...
直到 max_delay 或成功
```

添加随机抖动（jitter）避免雷群效应：

```python
delay = min(base_delay * (exponential_base ** attempt), max_delay)
if jitter:
    delay = delay * (0.5 + random.random())  # 0.5x ~ 1.5x
```

### 实现

```python
import random
import time
from openai import APITimeoutError, APIConnectionError, RateLimitError, APIError

def retry_with_exponential_backoff(
    func,
    max_retries=5,
    base_delay=1.0,
    max_delay=60.0,
    exponential_base=2.0,
    jitter=True,
):
    last_exception = None

    for attempt in range(max_retries + 1):
        try:
            return func()
        except (APITimeoutError, APIConnectionError, RateLimitError, APIError) as e:
            last_exception = e

            # 判断是否应该重试
            if isinstance(e, RateLimitError):
                should_retry = True
            elif isinstance(e, (APITimeoutError, APIConnectionError)):
                should_retry = True
            elif isinstance(e, APIError) and e.status_code >= 500:
                should_retry = True
            else:
                should_retry = False  # 4xx 客户端错误不重试

            if not should_retry or attempt == max_retries:
                raise

            # 计算延迟
            delay = min(base_delay * (exponential_base ** attempt), max_delay)
            if jitter:
                delay = delay * (0.5 + random.random())

            print(f"重试 {attempt + 1}/{max_retries}，等待 {delay:.1f}s...")
            time.sleep(delay)

    raise last_exception
```

## 超时控制

### 连接超时 vs 总超时

```python
# 方式 1：构造函数设置（推荐）
client = OpenAI(
    base_url="http://127.0.0.1:8000/v1",
    api_key="EMPTY",
    timeout=60.0,  # 连接 + 读取超时
)

# 方式 2：单次请求设置
response = client.chat.completions.create(
    model="hy3",
    messages=[...],
    timeout=120.0,  # 本次请求超时
)
```

### 流式模式的超时

流式模式下，timeout 是连接超时，不是总耗时超时。总耗时取决于生成的 token 数量。

## 生产级错误处理模式

### Hy3Client 封装

```python
class Hy3Client:
    def __init__(self, max_retries=3, timeout=60.0):
        self.client = OpenAI(base_url="http://127.0.0.1:8000/v1", api_key="EMPTY")
        self.max_retries = max_retries
        self.timeout = timeout

    def chat(self, messages, **kwargs):
        return retry_with_exponential_backoff(
            lambda: self._do_request(messages, **kwargs),
            max_retries=self.max_retries,
        )

    def _do_request(self, messages, **kwargs):
        return self.client.chat.completions.create(
            model="hy3",
            messages=messages,
            timeout=self.timeout,
            **kwargs,
        )
```

### 批量请求的并发控制

```python
def batch_call(prompts, max_concurrent=3, delay_between=0.5):
    results = []
    for i, prompt in enumerate(prompts):
        try:
            result = call_with_retry(prompt)
            results.append({"success": True, "result": result})
        except Exception as e:
            results.append({"success": False, "error": str(e)})

        # 请求间延迟
        if i < len(prompts) - 1:
            time.sleep(delay_between)

    return results
```

## 示例输出

```
Hy3 API Example 06: Error Handling & Retry
======================================================================

1. 常见错误类型
======================================================================

❌ APITimeoutError
   原因: 请求超时（默认 10 分钟）
   场景: 长文本生成、思考模式、高并发时
   处理: 增加 timeout 参数，或使用流式模式

❌ RateLimitError (429)
   原因: 请求频率超过限制
   场景: 高并发调用、未做限流
   处理: 实现指数退避重试、降低并发

4. 带重试的 API 调用演示
======================================================================

--- 正常调用 ---
  ✅ 成功: Python 是一种高级编程语言...
  延迟: 1.23s, Tokens: 85

--- 流式调用 ---
  ✅ 成功: Go 语言是 Google 开发的静态类型编程语言...
  延迟: 1.45s, TTFT: 0.32s

5. 批量请求的并发控制
======================================================================

[1/3] 处理: 什么是 Docker？...
  ✅ 成功 (1.12s)
[2/3] 处理: 什么是 Kubernetes？...
  ✅ 成功 (1.34s)
[3/3] 处理: 什么是微服务？...
  ✅ 成功 (1.21s)

[统计] 成功: 3/3, 失败: 0/3
```

## 生产环境清单

```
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
```

## 最佳实践

1. **区分可重试错误**：4xx 错误不重试，5xx/超时/限流可重试
2. **指数退避**：避免频繁重试加重服务端负担
3. **添加抖动**：避免多个客户端同时重试（雷群效应）
4. **限制重试次数**：防止无限重试
5. **流式模式**：长文本使用流式模式减少超时风险
6. **监控统计**：记录错误率、重试次数用于问题排查
