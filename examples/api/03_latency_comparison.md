# 03 — Non-streaming vs streaming

完整代码：[03_latency_comparison.py](03_latency_comparison.py)

## 运行

```bash
python examples/api/03_latency_comparison.py --runs 3
```

## 完整请求

两种请求的提示词和采样参数相同，区别只有 `stream`：

```json
{
  "model": "hy3",
  "messages": [
    {"role": "user", "content": "用不超过 120 字解释 HTTP keep-alive。"}
  ],
  "temperature": 0.9,
  "top_p": 1.0,
  "max_tokens": 256,
  "stream": false
}
```

```json
{
  "model": "hy3",
  "messages": [
    {"role": "user", "content": "用不超过 120 字解释 HTTP keep-alive。"}
  ],
  "temperature": 0.9,
  "top_p": 1.0,
  "max_tokens": 256,
  "stream": true
}
```

## 测量与响应解析

非流式总耗时从发起请求到获得完整响应：

```python
start = time.perf_counter()
response = client.chat.completions.create(..., stream=False)
total = time.perf_counter() - start
content = response.choices[0].message.content or ""
```

流式 TTFT（time to first token）从发起请求到收到第一个非空文本增量；总耗时到流结束：

```python
start = time.perf_counter()
first_token_at = None
parts = []
for chunk in client.chat.completions.create(..., stream=True):
    if not chunk.choices:
        continue
    text = chunk.choices[0].delta.content or ""
    if text:
        first_token_at = first_token_at or time.perf_counter()
        parts.append(text)
total = time.perf_counter() - start
ttft = first_token_at - start
```

## 示例输出

```text
run 1/3
run 2/3
run 3/3

mode           TTFT(s)  total(s)  chars
non-streaming        -     2.541     93
streaming        0.482     2.697     89
non-streaming        -     2.402     95
streaming        0.451     2.580     92
non-streaming        -     2.461     90
streaming        0.469     2.621     94

averages
non-streaming total: 2.468s
streaming TTFT:      0.467s
streaming total:     2.633s
```

示例数据不是 benchmark。模型生成长度、网络、服务负载、连接复用和缓存都会影响结果；对比时应在同一客户端位置、同一服务和相近时间窗口内运行多轮。
