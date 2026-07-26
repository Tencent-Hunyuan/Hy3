# Example 2 · Streaming（流式请求 + 逐 chunk 解析）

**目标**：开启 `stream=true`，边生成边接收，用于打字机效果 / 降低首 token 等待。

## 完整请求（Python）

```python
import os
from openai import OpenAI

client = OpenAI(
    base_url=os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
    api_key=os.getenv("HY3_API_KEY", "EMPTY"),
)
MODEL = os.getenv("HY3_MODEL", "hy3")

stream = client.chat.completions.create(
    model=MODEL,
    messages=[{"role": "user", "content": "用三句话讲讲 MoE 模型。"}],
    temperature=0.9,
    stream=True,
    extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}},
)

full = []
for chunk in stream:
    # 每个 chunk.choices[0].delta 只携带增量内容
    delta = chunk.choices[0].delta
    if delta.content:
        full.append(delta.content)
        print(delta.content, end="", flush=True)   # 实时打印
print("\n\n[累计]", "".join(full))
```

## 逐 chunk 解析

```jsonc
// chunk 1..N：正文片段
{"id":"chatcmpl-..","object":"chat.completion.chunk","model":"hy3",
 "choices":[{"index":0,"delta":{"content":"MoE"},"finish_reason":null}]}
// 最后一个 chunk：finish_reason 落定
{"choices":[{"delta":{},"finish_reason":"stop"}]}
```

- `delta.content`：本次增量文本（可能多次为空，只有 `finish_reason`）。
- `delta.reasoning_content`：思考模式下可能出现的推理过程增量（**TokenHub 托管端点不单独回传该字段**，思考内容体现在最终 `content` 中，见 reasoning_mode 示例）。
- 把每个 `delta.content` 拼接即为完整回复。

## 示例输出

```text
[首 token 时延] 0.01s
MoE（混合专家）模型由多个专用子网络"专家"和一个门控网络组成，推理时只激活部分相关专家来处理输入。相比稠密模型，它能在大幅扩大参数规模的同时保持较低的计算成本，提升训练与推理效率。典型应用如Mixtral、GPT-4传闻架构等，常用于平衡性能与算力开销的大模型场景。

[总耗时] 0.47s
[累计字符数] 135
```

> 技巧：聊天界面务必用 streaming，首 token 延迟显著低于非流式。
