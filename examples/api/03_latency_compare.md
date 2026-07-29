# 03 非流式与流式时延比较

代码：[03_latency_compare.py](03_latency_compare.py)

## 运行

```bash
python examples/api/03_latency_compare.py
python examples/api/03_latency_compare.py --demo
```

## 完整请求

两种模式必须复用同一模型、提示、思考开关和输出上限：

```python
request = {
    "model": config.model,
    "messages": [{"role": "user", "content": "列出三项显微图像分析前的质量检查。"}],
    "max_tokens": 256,
    "temperature": 0.2,
    "extra_body": {"thinking": {"type": "disabled"}},
}

non_stream = client.chat.completions.create(**request)
stream = client.chat.completions.create(**request, stream=True)
```

## 完整解析

```python
start = time.perf_counter()
first_token = None
for chunk in stream:
    data = chunk.model_dump(exclude_none=True)
    choices = data.get("choices") or []
    if (
        choices
        and (choices[0].get("delta") or {}).get("content")
        and first_token is None
    ):
        first_token = time.perf_counter() - start
total = time.perf_counter() - start
```

- 非流式只报告总耗时。
- 流式 TTFT 从发起请求到首个非空文本 delta。
- 首个角色 chunk 不算首 token。
- 单次结果只能用于接入诊断；正式基准应预热并重复多轮，报告分位数。

## 示例输出

```json
{
  "non_streaming": {"total_seconds": 0.842},
  "streaming": {
    "time_to_first_token_seconds": 0.214,
    "total_seconds": 0.906
  },
  "note": "demo 数值仅演示解析；真实时延受网络、负载和输出长度影响。"
}
```
