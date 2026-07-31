# Example 03：Non-Streaming vs Streaming（首 token 时延 / 总耗时对比）

> API 调用代码来源：[TokenHub 官方文档](https://cloud.tencent.com/document/product/1823/132252)
> 计时逻辑为 Python 标准库 `time`，用于对比两种模式的响应体验。

---

## 说明

| 指标 | 含义 |
|------|------|
| 首 token 时延（TTFT） | 从发出请求到收到第一个字的时间 |
| 总耗时 | 从发出请求到回答全部完成的时间 |

非流式：等模型全部生成完毕后一次性返回。
流式：模型边生成边返回，首 token 更快到达。

---

## Python

```python
import time
from openai import OpenAI

client = OpenAI(
    api_key="YOUR_API_KEY",
    base_url="https://tokenhub.tencentmaas.com/v1",
)

prompt = "请用 200 字介绍一下 Python 语言的特点。"

# ========== 非流式 ==========
start = time.time()
response = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": prompt}],
    temperature=0.9,
)
end = time.time()

print("【非流式】")
print(f"总耗时: {end - start:.2f}s")
print(f"回答: {response.choices[0].message.content[:50]}...")
print()

# ========== 流式 ==========
start = time.time()
ttft = None
full_content = ""

stream = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": prompt}],
    temperature=0.9,
    stream=True,
)
for chunk in stream:
    if chunk.choices and chunk.choices[0].delta.content:
        if ttft is None:
            ttft = time.time() - start
        full_content += chunk.choices[0].delta.content

end = time.time()

print("【流式】")
print(f"首 token 时延: {ttft:.2f}s")
print(f"总耗时: {end - start:.2f}s")
print(f"回答: {full_content[:50]}...")
```

---

## 预期输出格式

```
【非流式】
总耗时: 3.21s
回答: Python 是一种简洁、易读、功能强大的编程语言...

【流式】
首 token 时延: 0.45s
总耗时: 3.35s
回答: Python 是一种简洁、易读、功能强大的编程语言...
```

> 注：以上为示意格式，实际数值需运行后获取。

---

## 结论

- 总耗时两者接近（模型生成时间相同）
- 流式的首 token 时延远小于非流式的等待时间
- 用户体验上，流式"感觉更快"，适合聊天界面；非流式适合后台批处理

---

## 示例输出

```
【非流式】总耗时: 2.78s
回答: Python 是一种简洁易学的高级编程语言，以清晰的语法和缩进结构著称，代码可读性极高，适合初学者与专业开发者...

【流式】首 token 时延 (TTFT): 0.71s
【流式】总耗时: 2.67s
回答: Python 是一种高级、解释型、通用的编程语言，以简洁优雅的语法著称，强调代码可读性...

========================================
非流式总耗时:   2.78s
流式 TTFT:      0.71s
流式总耗时:     2.67s
========================================
结论：流式的 TTFT 远小于非流式总耗时，用户体验更好。
```
