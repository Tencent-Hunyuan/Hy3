# 03 Latency Comparison：非流式与流式时延

源码：[03_latency_comparison.py](03_latency_comparison.py)

## 运行

```bash
python api/examples/03_latency_comparison.py
```

## 完整请求

脚本对相同 prompt 发起两次独立请求：

```python
non_streaming = client.chat.completions.create(
    model=settings.model,
    messages=messages,
    stream=False,
    temperature=0.9,
    top_p=1.0,
    max_tokens=2048,
)

streaming = client.chat.completions.create(
    model=settings.model,
    messages=messages,
    stream=True,
    temperature=0.9,
    top_p=1.0,
    max_tokens=2048,
)
```

## 响应解析

- 非流式总耗时：请求前时间到完整 response 返回时间。
- 流式 TTFT：请求前时间到第一个非空 `delta.content` 到达时间。
- 流式总耗时：请求前时间到流结束时间。
- 如果流中没有 content，TTFT 返回 `null`，不伪造为 0。

两次请求会受到排队、网络和生成随机性的影响，因此示例只做客户端观测，不将一次采样当作模型性能基准。

## 示例输出

以下为格式示例：

```json
{
  "non_streaming": {
    "total_seconds": 4.82,
    "content": "Transformer 的核心是自注意力机制……"
  },
  "streaming": {
    "ttft_seconds": 0.91,
    "total_seconds": 4.95,
    "content": "Transformer 的核心是自注意力机制……"
  }
}
```
