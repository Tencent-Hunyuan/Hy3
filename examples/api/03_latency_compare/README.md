# 03 – Non-streaming vs Streaming（首 token / 总耗时）

对比同一 prompt 下两种模式的时延特征。

## 运行

```bash
python latency_compare.py
```

## 完整请求

两种模式请求体相同，仅 `stream` 不同：

```json
{
  "model": "hy3",
  "messages": [
    {"role": "user", "content": "请用约 120 字介绍 Hy3 模型的架构特点。"}
  ],
  "temperature": 0.9,
  "top_p": 1.0,
  "max_tokens": 256,
  "stream": false
}
```

流式时额外：`"stream": true, "stream_options": {"include_usage": true}`。

## 响应解析 / 指标定义

| 指标 | 非流式 | 流式 |
|:---|:---|:---|
| **TTFT**（首 token 时延） | 近似等于整包返回耗时（客户端一次才看到文本） | 从发请求到收到**第一个非空** `delta.content`（或 `reasoning_content`）的时间 |
| **Total** | 收到完整 JSON 的时间 | 收到最后一个 chunk / `[DONE]` 的时间 |
| 正文 | `choices[0].message.content` | 拼接所有 `delta.content` |

> 数值受网络、排队、思考模式、`max_tokens` 影响，请以本机多次平均为准。流式的价值通常在于 **更早开始渲染**（TTFT 更小），总耗时未必更短。

## 示例输出

```text
=== Compare ===
TTFT  stream=412.35 ms  vs  non-stream≈1850.12 ms
Total stream=1920.40 ms vs non-stream=1850.12 ms
```

说明：流式 TTFT 明显更低，总耗时接近；适合打字机式 UI / 长文本交互。
