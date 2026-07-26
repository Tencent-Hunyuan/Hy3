# Example 3 · Non-streaming vs Streaming（首 token 时延 / 总耗时）

**目标**：用同一问题对比两种模式的延迟，量化 streaming 在「首 token」上的优势。

## 完整请求（Python）

```python
import os, time
from openai import OpenAI

client = OpenAI(
    base_url=os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
    api_key=os.getenv("HY3_API_KEY", "EMPTY"),
)
MODEL = os.getenv("HY3_MODEL", "hy3")
PROMPT = "请写一段 200 字左右的混元大模型介绍。"

# 非流式：一次性拿到完整结果，只能测总耗时
t0 = time.time()
r = client.chat.completions.create(
    model=MODEL, messages=[{"role": "user", "content": PROMPT}],
    temperature=0.9, stream=False,
    extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}},
)
non_stream_total = time.time() - t0

# 流式：记录首 token 时延 + 总耗时（完整消费流，不提前中断）
t1 = time.time()
first = None
for chunk in client.chat.completions.create(
    model=MODEL, messages=[{"role": "user", "content": PROMPT}],
    temperature=0.9, stream=True,
    extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}},
):
    if chunk.choices[0].delta.content:
        if first is None:
            first = time.time() - t1
stream_total = time.time() - t1

print(f"非流式 总耗时: {non_stream_total:.2f}s (无首 token 概念)")
print(f"流式   首token: {first:.2f}s, 总耗时: {stream_total:.2f}s")
```

## 响应解析

非流式返回完整 `message.content`；流式返回若干 `chat.completion.chunk`。
延迟指标：
- **首 token 时延 (TTFT)**：从发请求到收到第一个 `delta.content` 的耗时。
- **总耗时 (E2E)**：到 `finish_reason` 落定为止。

## 示例输出

```text
非流式 总耗时: 3.89s (无首 token 概念)
流式   首token: 0.62s, 总耗时: 2.42s
```

> 结论：流式**首 token 延迟远低于**非流式（0.62s vs 一次性等待 3.89s，用户更早看到响应），本例总耗时也更短。交互式场景优先选流式。
