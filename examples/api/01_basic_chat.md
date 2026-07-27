# 01 · Basic chat（单轮与多轮）

[返回索引](./README.md) · [查看脚本](./01_basic_chat.py)

## 完整请求

脚本先发送单轮请求：

```python
{
    "model": config.model,
    "messages": [{"role": "user", "content": "请用一句话介绍你自己。"}],
    "temperature": 0.9,
    "top_p": 1.0,
    "max_tokens": 512,
    "extra_body": reasoning_extra_body(config, enabled=False),
}
```

收到回复后，应用显式维护历史，再发送第二次完整请求：

```python
{
    "model": config.model,
    "messages": [
        {"role": "user", "content": "请用一句话介绍你自己。"},
        {"role": "assistant", "content": first["content"]},
        {"role": "user", "content": "请列出你最擅长的三类开发任务。"},
    ],
    "temperature": 0.9,
    "top_p": 1.0,
    "max_tokens": 512,
    "extra_body": reasoning_extra_body(config, enabled=False),
}
```

Chat Completions API 本身不保存会话；下一轮需要由客户端回传需要保留的历史。

## 完整响应解析

`completion_summary` 校验 `choices[0].message`，并解析：

- `message.content`：最终回答；
- `message.reasoning_content`：可选思考内容；
- `message.tool_calls`：可选工具调用；
- `finish_reason`：`stop`、`length` 或 `tool_calls` 等；
- `usage.prompt_tokens`、`completion_tokens`、`total_tokens`。

第二轮只需要文本历史，因此脚本回填 `content`。工具/思考循环应使用 [04 Tool calling](./04_tool_calling.md) 的完整 assistant 消息保留方式。

## 运行

```bash
python examples/api/01_basic_chat.py
```

## 示例输出

以下为便于理解字段的结构示例，实时内容和 token 数会变化：

```text
Single-turn response:
{
  "model": "hy3",
  "content": "我是 Hy3，可以协助完成推理、编程和智能体任务。",
  "reasoning_content": null,
  "tool_calls": [],
  "finish_reason": "stop",
  "usage": {"prompt_tokens": 16, "completion_tokens": 25, "total_tokens": 41}
}

Multi-turn response:
{
  "content": "我擅长代码生成与重构、复杂问题推理、工具调用与工作流编排。",
  "finish_reason": "stop"
}
```
