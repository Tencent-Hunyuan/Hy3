# Example 02: Streaming — 流式请求 + 逐 chunk 解析

## 概述

本示例展示 Hy3 API 的流式输出能力：
- 基础流式调用：逐 token 输出
- 流式响应解析：提取 chunk 中的各个字段
- 实时打字机效果：模拟 ChatGPT 式的逐字显示
- 流式 + 思考模式：分离思考过程和正式回复

## 前置条件

- vLLM/SGLang 服务已启动
- `pip install openai`

## 快速运行

```bash
python examples/02_streaming.py
```

## 代码解析

### 1. 基础流式调用

设置 `stream=True` 即可启用流式输出：

```python
stream = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "用三句话介绍人工智能的发展历史。"}],
    temperature=0.9,
    top_p=1.0,
    stream=True,
)

for chunk in stream:
    if not chunk.choices:
        continue
    content = chunk.choices[0].delta.content
    if content:
        print(content, end="", flush=True)
```

**关键区别：**
- 非流式：`response.choices[0].message.content`
- 流式：`chunk.choices[0].delta.content`（增量内容）

### 2. 流式响应解析

每个 chunk 的结构：

```python
chunk = {
    "id": "chatcmpl-xxx",
    "model": "hy3",
    "created": 1700000000,
    "choices": [{
        "index": 0,
        "delta": {
            "role": "assistant",  # 仅第一个 chunk
            "content": "你好",    # 增量内容
        },
        "finish_reason": "stop"  # 仅最后一个有效 chunk
    }],
    "usage": {  # 需要 stream_options={"include_usage": True}
        "prompt_tokens": 15,
        "completion_tokens": 128,
        "total_tokens": 143
    }
}
```

### 3. 获取 Token 用量

默认情况下流式响应不包含 usage，需要显式开启：

```python
stream = client.chat.completions.create(
    ...,
    stream=True,
    stream_options={"include_usage": True},  # 关键参数
)
```

usage 会在最后一个 chunk 中返回。

### 4. 流式 + 思考模式

开启 reasoning_effort="high" 时，思考内容通过 `reasoning_content` 字段返回：

```python
for chunk in stream:
    delta = chunk.choices[0].delta

    # 思考过程
    if hasattr(delta, "reasoning_content") and delta.reasoning_content:
        print(delta.reasoning_content, end="", flush=True)

    # 正式回复
    if delta.content:
        print(delta.content, end="", flush=True)
```

## 示例输出

```
Hy3 API Example 02: Streaming
============================================================
1. 基础流式调用
============================================================

Hy3: 人工智能的发展经历了三个主要阶段：1950-1970年代的符号主义时期，...

2. 流式响应解析
============================================================

[解析每个 chunk]
  Chunk 0: {"index": 0, "id": "chatcmpl-xxx", "role": "assistant", "content": "机"}
  Chunk 1: {"index": 0, "id": "chatcmpl-xxx", "content": "器"}
  ...
  Chunk 15: {"index": 0, "finish_reason": "stop", "usage": {...}}

[完整回复] 机器学习是人工智能的一个子领域...
[总 chunk 数] 16

3. 打字机效果 + 性能统计
============================================================

[首 token 时延: 0.352s]
Hy3: 春
     风
     拂
     面
     ...

[性能统计]
  首 token 时延 (TTFT): 0.352s
  总耗时: 3.21s
  输出速率: ~45.2 chars/s
```

## 性能指标

| 指标 | 说明 | 典型值 |
|:---|:---|:---|
| TTFT (Time To First Token) | 首 token 时延 | 0.3-1.0s |
| TPS (Tokens Per Second) | 输出速率 | 30-50 tokens/s |
| Total Time | 总耗时 | 取决于输出长度 |

## 最佳实践

1. **Chat UI 场景**：使用流式模式，用户看到逐字输出，体验更好
2. **错误处理**：流式传输可能中断，建议捕获异常并返回已获取的内容
3. **超时设置**：流式模式的 timeout 是连接超时，不是总耗时超时
4. **Token 统计**：使用 `stream_options={"include_usage": True}` 获取准确的 token 用量
