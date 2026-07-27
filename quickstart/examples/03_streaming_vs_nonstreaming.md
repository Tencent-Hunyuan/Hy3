# Example 03: Non-streaming vs Streaming — 首 token 时延 / 总耗时对比

## 概述

本示例对比非流式和流式两种调用方式的性能差异：
- 非流式：等待完整响应后一次性返回
- 流式：逐 token 返回，首 token 时延更低
- 性能对比：统计 TTFT、总吞吐量等指标

## 前置条件

- vLLM/SGLang 服务已启动
- `pip install openai`

## 快速运行

```bash
python examples/03_streaming_vs_nonstreaming.py
```

## 核心概念

### Non-streaming（非流式）

```
用户发送请求 ──────────────────────────────► 收到完整响应
                 等待全部生成完成
                 TTFT = Total Time
```

- **优点**：实现简单，一次拿到完整结果
- **缺点**：首 token 时延 = 总耗时，用户需等待全部生成完成

### Streaming（流式）

```
用户发送请求 ──► 收到第1个chunk(TTFT) ──► ... ──► 收到最后chunk
                 开始显示内容                      生成完成
```

- **优点**：首 token 时延低，用户几乎立即看到输出
- **缺点**：需要逐 chunk 解析，代码稍复杂

## 性能对比

| 指标 | Non-streaming | Streaming | 说明 |
|:---|:---|:---|:---|
| 首 token 时延 (TTFT) | = Total Time | 0.3-1.0s | 流式显著更低 |
| 总耗时 | T | T + ε | 两者接近，流式略慢 |
| 用户感知等待 | 长 | 短 | 流式体验更好 |
| Token 统计 | 响应中直接返回 | 需 `stream_options` | 流式需额外配置 |

## 代码对比

### Non-streaming

```python
response = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "..."}],
    stream=False,
)
content = response.choices[0].message.content  # 一次拿到完整内容
```

### Streaming

```python
stream = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "..."}],
    stream=True,
    stream_options={"include_usage": True},
)

content_parts = []
for chunk in stream:
    if chunk.choices and chunk.choices[0].delta.content:
        content_parts.append(chunk.choices[0].delta.content)
content = "".join(content_parts)  # 拼接所有 chunk
```

## 示例输出

```
性能对比: Non-streaming vs Streaming
======================================================================

--- 测试 1/3 ---
Prompt: 用三句话介绍 Python 语言的特点。...
  [Non-streaming] 运行中... 完成 (2.15s)
  [Streaming]     运行中... 完成 (2.23s)

对比结果
======================================================================
指标                  Non-streaming       Streaming           差异
----------------------------------------------------------------------

测试 1: 用三句话介绍 Python 语言的特点。...
  首 token 时延            2.15s           0.38s           1.77s
  总耗时                   2.15s           2.23s          -0.08s
  吞吐量 (tok/s)             N/A          42.3

测试 2: 写一个快速排序算法的 Python 实现...
  首 token 时延            3.82s           0.45s           3.37s
  总耗时                   3.82s           3.91s          -0.09s

总结
======================================================================
平均首 token 时延 (TTFT):
  Non-streaming: 3.02s
  Streaming:     0.42s
  流式快了 2.60s

平均总耗时:
  Non-streaming: 3.02s
  Streaming:     3.08s

💡 结论:
  - 流式模式的首 token 时延显著低于非流式（通常快 50%+）
  - 总耗时两者接近，流式略慢（因 chunk 解析开销）
  - 用户体验：流式模式下用户感知等待时间更短
```

## 使用建议

| 场景 | 推荐模式 | 原因 |
|:---|:---|:---|
| Chat UI | ✅ Streaming | 用户看到逐字输出，体验好 |
| API 后端处理 | ✅ Non-streaming | 代码更简单 |
| 批量处理任务 | ✅ Non-streaming | 减少网络开销 |
| 长文本生成 | ✅ Streaming | 避免超时，实时反馈 |
| Function Calling | ✅ Non-streaming | 结构化输出更可靠 |
| 实时对话 | ✅ Streaming | 低延迟体验 |

## 关键指标说明

- **TTFT (Time To First Token)**：从发送请求到收到第一个 token 的时间，决定用户感知延迟
- **TPS (Tokens Per Second)**：每秒生成的 token 数，决定输出流畅度
- **Total Time**：从请求开始到生成完成的总时间
