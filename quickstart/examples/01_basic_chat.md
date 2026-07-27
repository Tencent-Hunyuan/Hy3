# Example 01: Basic Chat — 单轮 / 多轮对话

## 概述

本示例展示 Hy3 API 的基础对话能力，包括：
- 单轮对话：发送一条消息，获取回复
- 多轮对话：维护上下文，实现连续对话
- System Prompt：通过 system 消息控制模型行为

## 前置条件

- vLLM/SGLang 服务已启动
- `pip install openai`

## 快速运行

```bash
python examples/01_basic_chat.py
```

## 代码解析

### 1. 单轮对话

最简单的调用方式，发送一条消息获取回复：

```python
from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:8000/v1", api_key="EMPTY")

response = client.chat.completions.create(
    model="hy3",
    messages=[
        {"role": "user", "content": "你好！请简单介绍一下你自己。"},
    ],
    temperature=0.9,
    top_p=1.0,
)

print(response.choices[0].message.content)
```

**关键参数：**
- `model`: 固定为 `"hy3"`
- `messages`: 消息数组，每条包含 `role` 和 `content`
- `temperature`: 采样温度，推荐 `0.9`
- `top_p`: 核采样概率，推荐 `1.0`

### 2. 多轮对话

多轮对话的核心是**维护 messages 列表**，将每轮的 user 消息和 assistant 回复都追加到历史中：

```python
messages = [
    {"role": "system", "content": "你是一个友好的 AI 助手。"},
]

# 第一轮
messages.append({"role": "user", "content": "什么是 Python？"})
response = client.chat.completions.create(model="hy3", messages=messages)
messages.append({"role": "assistant", "content": response.choices[0].message.content})

# 第二轮（包含完整上下文）
messages.append({"role": "user", "content": "能举个例子吗？"})
response = client.chat.completions.create(model="hy3", messages=messages)
```

**要点：**
- 每轮对话后，必须将 assistant 的回复追加到 messages
- 这样模型才能"记住"之前的对话内容
- 上下文过长时，考虑截断或摘要早期消息

### 3. System Prompt

通过 `system` 角色控制模型的行为风格：

```python
messages = [
    {"role": "system", "content": "你是一个资深工程师，用专业但易懂的方式解释技术概念。"},
    {"role": "user", "content": "解释什么是递归"},
]
```

同一问题搭配不同 system prompt，会得到风格迥异的回答。

## 响应结构

```python
response = client.chat.completions.create(...)

# 主要字段
response.choices[0].message.content   # 模型回复内容
response.choices[0].finish_reason     # 结束原因："stop" 正常结束
response.usage.prompt_tokens          # 输入 token 数
response.usage.completion_tokens      # 输出 token 数
response.usage.total_tokens           # 总 token 数
```

## 示例输出

```
Hy3 API Example 01: Basic Chat
============================================================
1. 单轮对话 (Single-turn)
============================================================

用户: 你好！请简单介绍一下你自己。
Hy3:  你好！我是 Hy3，由腾讯混元团队研发的混合专家模型。我拥有 295B 参数，擅长对话、推理、编程等多种任务。

[Token 用量] prompt=15, completion=45, total=60

2. 多轮对话 (Multi-turn)
============================================================

用户: 什么是 Python 的装饰器？
小 Hy: 装饰器是 Python 的一种语法糖，使用 @ 符号来修改函数或类的行为...

用户: 能给一个实际使用的例子吗？
小 Hy: 当然！这是一个计时装饰器的例子...
```

## 常见问题

**Q: 多轮对话时模型"忘记"了之前的回答？**
A: 确保每轮都将 assistant 回复追加到 messages 中。

**Q: 如何控制模型的输出长度？**
A: 使用 `max_tokens` 参数限制最大输出 token 数。

**Q: system prompt 有什么最佳实践？**
A: 明确指定角色、回答风格、语言偏好，避免过于模糊的指令。
