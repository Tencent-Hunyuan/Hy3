# Example 1 · Basic Chat（单轮 / 多轮）

**目标**：用最少的代码完成一次对话，并扩展到带上下文的多轮对话。

## 完整请求（Python）

```python
import os
from openai import OpenAI

client = OpenAI(
    base_url=os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
    api_key=os.getenv("HY3_API_KEY", "EMPTY"),
)
MODEL = os.getenv("HY3_MODEL", "hy3")

# 单轮
r1 = client.chat.completions.create(
    model=MODEL,
    messages=[{"role": "user", "content": "请用通俗的语言，用三句话介绍什么是 MoE（混合专家）大模型。"}],
    temperature=0.9,
    extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}},
)
print("单轮：", r1.choices[0].message.content)

# 多轮：把历史消息拼进 messages
messages = [
    {"role": "user", "content": "请用通俗的语言，用三句话介绍什么是 MoE（混合专家）大模型。"},
    {"role": "assistant", "content": r1.choices[0].message.content},
    {"role": "user", "content": "相比稠密模型，它的主要优势是什么？"},  # 依赖上文
]
r2 = client.chat.completions.create(
    model=MODEL,
    messages=messages,
    temperature=0.9,
    extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}},
)
print("多轮：", r2.choices[0].message.content)
```

## 完整响应解析

```json
{
  "id": "chatcmpl-abc123",
  "object": "chat.completion",
  "model": "hy3",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "Hy3 是腾讯混元团队开源的 295B MoE 模型……",
        "reasoning_content": null
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {"prompt_tokens": 12, "completion_tokens": 48, "total_tokens": 60}
}
```

- `choices[0].message.content`：模型回复文本。
- `finish_reason == "stop"`：正常结束；`"length"` 表示触到 `max_tokens` 被截断。
- `usage`：token 用量，用于估算成本。

## 示例输出

```text
单轮： MoE大模型就像一家公司有好多各管一摊的专家，每个专家只擅长解决某类问题。
你问它问题时，它先有个"调度员"判断该找哪几个专家，只让相关的专家出来干活。
这样既保持了大模型能力强，又不用每次都全员上阵，所以更省算力、跑得更快。
多轮： 相比传统的"稠密模型"（每次回答问题都把全部参数、所有神经元都算一遍），MoE 的主要优势可以用大白话说是这几点：

1. 省算力、跑得快：稠密模型像全班同学不管啥题都一起做；MoE 只叫相关专家动手，所以同样参数规模下，推理更便宜、更轻快。
2. 容量大还不暴涨成本：MoE 可以多挂专家来扩"知识面"，但每次只用一小部分，成本可控。
3. 更擅长多面手任务：不同专家可以分工学不同领域，整体更像"团队作战"，比单个全能但忙不过来的稠密模型更灵活。

简单说：稠密模型是"一个人硬扛所有活"，MoE 是"找对的人干对的活"，所以又快又省还能装。
usage： CompletionUsage(completion_tokens=202, prompt_tokens=118, total_tokens=320, ...)
```

> 要点：多轮对话靠**你自己维护 `messages` 列表**（把 assistant 回复 append 回去），模型本身无状态。
