# 03 · Non-streaming vs streaming（时延比较）

[返回索引](./README.md) · [查看脚本](./03_latency_compare.py)

## 完整请求

两个模式共享同一份基础参数：

```python
{
    "model": config.model,
    "messages": [
        {"role": "user", "content": "请用三句话解释 API 幂等性。"}
    ],
    "temperature": 0.9,
    "top_p": 1.0,
    "max_tokens": 256,
    "extra_body": reasoning_extra_body(config, enabled=False),
}
```

非流式直接发送上面的请求；流式只增加：

```python
{
    **request,
    "stream": True,
    "stream_options": {"include_usage": True},
}
```

## 完整响应与指标解析

- 非流式总耗时：从调用前到完整 completion 返回；
- 流式首输出：第一个非空 `reasoning_content` 或 `content` 的时间；
- 流式首可见 token：第一个非空 `content` 的时间；
- 流式总耗时：完整消费流到结束的时间。

首 chunk 可能只有 role，思考模式也可能先返回 reasoning，因此“收到首 chunk”不等于“用户看到首 token”。脚本区分了这三者。

两个请求会分别采样和生成回答，不能把一次结果当作严谨 benchmark。建议 `--warmup` 后运行多次，固定网络、提示词和参数，再报告中位数与高分位数。

## 运行

```bash
python examples/api/03_latency_compare.py --warmup
```

## 示例输出

时延为说明格式的示例，不代表服务 SLA：

```json
{
  "non_streaming": {"total_seconds": 2.84},
  "streaming": {
    "first_output_seconds": 0.46,
    "first_content_seconds": 0.46,
    "total_seconds": 2.91
  },
  "note": "Each mode generates a separate answer; compare several runs."
}
```

流式通常改善用户感知的首 token 时延，但不会保证总耗时更短。
