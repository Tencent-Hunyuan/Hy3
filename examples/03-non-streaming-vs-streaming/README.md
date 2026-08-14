# Example 03: Non-Streaming vs Streaming

非流式与流式请求的延迟对比：首 token 时延（TTFT）与总耗时。

---

## 覆盖场景

1. **非流式请求**：测量端到端耗时
2. **流式请求**：测量首 token 时延（TTFT）和总耗时
3. **对比分析**：展示两种模式的适用场景

---

## 核心指标

| 指标 | 说明 |
|:---|:---|
| **TTFT**（Time to First Token） | 从发送请求到收到第一个 token 的时间（仅流式可测） |
| **Total Time** | 从发送请求到收到完整响应的时间 |
| **TPS**（Tokens Per Second） | 生成速度（completion_tokens / generation_time） |

---

## 请求

```python
from openai import OpenAI
import time

client = OpenAI(base_url="https://tokenhub.tencentmaas.com/v1", api_key="YOUR_API_KEY")

prompt = "请详细解释面向对象编程的四大特性：封装、继承、多态、抽象。每个特性给出一个 Python 代码示例。"

# ------------------ 非流式 ------------------
start = time.time()
response = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": prompt}],
    temperature=0.9,
    stream=False,
)
non_stream_time = time.time() - start
non_stream_tokens = response.usage.completion_tokens

print(f"[非流式] 总耗时: {non_stream_time:.2f}s, "
      f"生成 tokens: {non_stream_tokens}, "
      f"TPS: {non_stream_tokens / non_stream_time:.1f}")

# ------------------ 流式 ------------------
start = time.time()
ttft = None
completion_tokens = 0

stream = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": prompt}],
    temperature=0.9,
    stream=True,
)

for chunk in stream:
    if ttft is None and chunk.choices[0].delta.content:
        ttft = time.time() - start  # 首 token 时延
    if chunk.choices[0].delta.content:
        completion_tokens += 1
    if chunk.usage:
        completion_tokens = chunk.usage.completion_tokens  # 更精确

stream_time = time.time() - start

print(f"[流式]   TTFT: {ttft:.2f}s, 总耗时: {stream_time:.2f}s, "
      f"生成 tokens: {completion_tokens}, "
      f"TPS: {completion_tokens / (stream_time - ttft):.1f}")
```

### 示例输出

```
[非流式] 总耗时: 12.34s, 生成 tokens: 452, TPS: 36.6
[流式]   TTFT: 0.85s, 总耗时: 12.89s, 生成 tokens: 458, TPS: 38.0

--- 对比总结 ---
首 token 时延 (TTFT):      0.85s （仅流式可测）
非流式总耗时:             12.34s
流式总耗时:               12.89s
流式用户体验优势:          用户在第 0.85s 即看到内容开始生成
                         而非流式需要等待 12.34s 才能看到结果
```

---

## 适用场景

| 场景 | 推荐模式 | 原因 |
|:---|:---|:---|
| 聊天应用 / 对话 UI | **流式** | 即时反馈，用户体验好 |
| 长文本生成（代码、文章） | **流式** | 逐字显示，降低感知等待 |
| API 集成 / 后台批处理 | **非流式** | 代码简单，单次返回完整结果 |
| 需要完整结果后才能处理 | **非流式** | 解析逻辑简单 |
| 需要测量生成进度 | **流式** | 可实时更新进度条 |
