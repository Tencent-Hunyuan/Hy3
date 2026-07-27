# Example 05: Reasoning Mode — 思考过程开 / 关 对比

## 概述

本示例展示 Hy3 的思考模式（Reasoning Mode）：
- no_think 模式：直接回复，不展示思考过程
- high 模式：深度思维链，展示完整推理过程
- 对比分析：同一问题在不同模式下的输出差异

## 前置条件

- vLLM/SGLang 服务已启动
- `pip install openai`

## 快速运行

```bash
python examples/05_reasoning_mode.py
```

## 核心概念

Hy3 支持三种 `reasoning_effort` 级别：

| 级别 | 说明 | 适用场景 |
|:---|:---|:---|
| `"no_think"` | 默认，直接回复 | 日常对话、简单问答 |
| `"low"` | 轻度思考 | 中等复杂度任务 |
| `"high"` | 深度思维链 | 数学推理、复杂编程、逻辑分析 |

## 代码解析

### 1. 开启思考模式

通过 `extra_body` 参数传入 `reasoning_effort`：

```python
response = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "证明根号2是无理数。"}],
    temperature=0.9,
    top_p=1.0,
    extra_body={
        "chat_template_kwargs": {
            "reasoning_effort": "high"
        }
    },
)
```

### 2. 流式模式下分离思考内容

开启 `reasoning_effort="high"` 时，思考内容通过 `reasoning_content` 字段返回：

```python
stream = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "..."}],
    stream=True,
    extra_body={
        "chat_template_kwargs": {
            "reasoning_effort": "high"
        }
    },
)

for chunk in stream:
    delta = chunk.choices[0].delta

    # 思考过程（reasoning_content 字段）
    if hasattr(delta, "reasoning_content") and delta.reasoning_content:
        print(delta.reasoning_content, end="", flush=True)

    # 正式回复（content 字段）
    if delta.content:
        print(delta.content, end="", flush=True)
```

### 3. 非流式模式获取思考内容

```python
response = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "..."}],
    extra_body={
        "chat_template_kwargs": {
            "reasoning_effort": "high"
        }
    },
)

msg = response.choices[0].message
print(f"思考过程: {msg.reasoning_content}")  # 思考内容
print(f"正式回复: {msg.content}")            # 最终回复
```

## 示例输出

```
Hy3 API Example 05: Reasoning Mode
======================================================================

1. 基础对比: no_think vs high
======================================================================

问题: 一个水池有两个水管，A 管注满需要 6 小时，B 管排空需要 8 小时。两管同时打开，多久能注满？

--- no_think 模式（直接回复）---
回复: 假设水池容量为 1，A 管速度 1/6，B 管速度 -1/8。两管同开速度 = 1/6 - 1/8 = 1/24。所以需要 24 小时。
耗时: 1.23s | Tokens: 85

--- high 模式（深度思考）---
思考过程:
让我仔细分析这道题。
首先，我需要明确几个条件：
1. A 管单独注满需要 6 小时，所以 A 管的注水速度是 1/6 池/小时
2. B 管单独排空需要 8 小时，所以 B 管的排水速度是 1/8 池/小时
...

回复: 设水池容量为 1。
- A 管注水速度：1/6 池/小时
- B 管排水速度：1/8 池/小时
- 净注水速度：1/6 - 1/8 = 4/24 - 3/24 = 1/24 池/小时
- 注满时间：1 ÷ 1/24 = 24 小时

答：两管同时打开，需要 24 小时注满。
耗时: 5.67s | Tokens: 342

2. 流式模式下的思考过程
======================================================================

问题: 证明：对于任意正整数 n，n^3 - n 能被 6 整除。

[思考过程] (523 字符)
让我思考如何证明 n^3 - n 能被 6 整除。
首先，我可以因式分解：n^3 - n = n(n^2 - 1) = n(n-1)(n+1)
这是三个连续整数的乘积...
...

[正式回复]
证明：对于任意正整数 n，n³ - n 能被 6 整除。

**因式分解：**
n³ - n = n(n² - 1) = n(n-1)(n+1)

**分析：**
这是三个连续整数的乘积...
```

## 性能对比

| 模式 | 耗时 | Token 消耗 | 思考长度 | 回复长度 |
|:---|:---|:---|:---|:---|
| no_think | ~1.2s | ~85 | 0 | ~150 |
| low | ~3.0s | ~180 | ~200 | ~180 |
| high | ~5.7s | ~342 | ~500 | ~200 |

**注意**：high 模式的 token 消耗约为 no_think 的 3-10 倍。

## 使用建议

### 按任务类型选择

| 任务类型 | 推荐模式 | 原因 |
|:---|:---|:---|
| 日常对话 | no_think | 快速响应，无需深度思考 |
| 知识问答 | no_think | 事实性问题直接回答 |
| 数学计算 | high | 需要逐步推理 |
| 代码生成 | low/high | 需要逻辑推理 |
| 逻辑推理 | high | 需要深度分析 |
| 数据分析 | low | 中等复杂度 |

### 成本控制

- high 模式 token 消耗约为 no_think 的 3-10 倍
- 生产环境建议：默认 no_think，复杂场景动态切换 high
- 使用 streaming 模式改善用户体验

### 最佳实践

1. **默认使用 no_think**：大多数场景足够，响应更快
2. **复杂任务切换 high**：数学、编程、推理等需要深度思考的任务
3. **流式分离展示**：在 UI 中分别展示思考过程和正式回复
4. **监控 token 消耗**：high 模式成本更高，注意控制使用频率
