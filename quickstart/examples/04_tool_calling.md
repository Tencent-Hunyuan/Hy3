# Example 04: Tool Calling — 单次调用 + 多轮工具循环

## 概述

本示例展示 Hy3 API 的工具调用（Function Calling）能力：
- 定义工具：声明可用的函数工具
- 单次工具调用：模型决定调用哪个工具
- 多轮工具循环：模型可能连续调用多个工具
- 强制工具调用：通过 tool_choice 控制

## 前置条件

- vLLM/SGLang 服务已启动，并启用了工具调用：

```bash
# vLLM
vllm serve tencent/Hy3 \
  --tool-call-parser hy_v3 \
  --enable-auto-tool-choice \
  ...

# SGLang
python3 -m sglang.launch_server \
  --tool-call-parser hunyuan \
  ...
```

- `pip install openai`

## 快速运行

```bash
python examples/04_tool_calling.py
```

## 代码解析

### 1. 定义工具

工具使用 OpenAI 格式定义：

```python
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "获取指定城市的天气信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "城市名称，如 北京、上海、深圳",
                    },
                    "unit": {
                        "type": "string",
                        "enum": ["celsius", "fahrenheit"],
                        "description": "温度单位",
                    },
                },
                "required": ["location"],
            },
        },
    },
]
```

**要点：**
- `name`: 函数名称，模型会用这个名字调用
- `description`: 函数描述，帮助模型理解何时应该调用
- `parameters`: JSON Schema 格式的参数定义
- `required`: 必填参数列表

### 2. 单次工具调用流程

```
用户提问 → 模型返回 tool_calls → 执行工具 → 将结果返回模型 → 模型生成最终回复
```

```python
# 第一轮：模型决定调用工具
response = client.chat.completions.create(
    model="hy3",
    messages=messages,
    tools=tools,
    tool_choice="auto",
)

assistant_message = response.choices[0].message

if assistant_message.tool_calls:
    # 将助手消息加入历史
    messages.append(assistant_message)

    # 执行工具调用
    for call in assistant_message.tool_calls:
        result = execute_tool(call.function.name, json.loads(call.function.arguments))
        messages.append({
            "role": "tool",
            "tool_call_id": call.id,
            "content": json.dumps(result),
        })

    # 第二轮：模型根据工具结果生成回复
    final_response = client.chat.completions.create(
        model="hy3",
        messages=messages,
    )
    print(final_response.choices[0].message.content)
```

### 3. 工具调用响应结构

```python
assistant_message.tool_calls = [
    {
        "id": "call_xxx",           # 唯一标识
        "type": "function",
        "function": {
            "name": "get_weather",   # 函数名
            "arguments": '{"location": "北京", "unit": "celsius"}'  # JSON 字符串
        }
    }
]
```

### 4. 强制工具调用

通过 `tool_choice` 参数控制模型的工具调用行为：

```python
# 自动决定（默认）
tool_choice="auto"

# 强制调用至少一个工具
tool_choice="required"

# 强制调用指定工具
tool_choice={"type": "function", "function": {"name": "get_weather"}}

# 禁止调用工具
tool_choice="none"
```

### 5. 多轮工具循环

模型可能需要连续调用多个工具来完成任务：

```python
for round_num in range(max_rounds):
    response = client.chat.completions.create(
        model="hy3",
        messages=messages,
        tools=tools,
        tool_choice="auto",
    )

    if response.choices[0].message.tool_calls:
        # 执行工具并继续
        ...
    else:
        # 模型生成最终回复
        break
```

## 完整工具注册模式

```python
# 工具注册表
TOOL_REGISTRY = {
    "get_weather": get_weather,
    "calculate": calculate,
}

# 执行工具
def execute_tool(name, arguments):
    func = TOOL_REGISTRY.get(name)
    if not func:
        return {"error": f"Unknown tool: {name}"}
    return func(**arguments)
```

## 示例输出

```
Hy3 API Example 04: Tool Calling
============================================================
1. 单次工具调用
============================================================

用户: 北京今天天气怎么样？

模型决定调用工具:
  🔧 工具调用: get_weather
     参数: {"location": "北京", "unit": "celsius"}
  📋 执行结果: {"location": "北京", "temperature": 28, "condition": "晴", "humidity": 45}

最终回复: 北京今天天气晴朗，气温 28°C，湿度 45%，非常适合户外活动。

2. 多轮工具循环
============================================================

用户: 现在几点了？另外帮我算一下，如果北京现在 28 度，转换成华氏度是多少？

--- 第 1 轮 ---
模型调用工具:
  🔧 工具调用: get_current_time
     参数: {"timezone": "Asia/Shanghai"}
  📋 执行结果: {"timezone": "Asia/Shanghai", "datetime": "2026-07-27 15:30:00"}

--- 第 2 轮 ---
模型调用工具:
  🔧 工具调用: calculate
     参数: {"expression": "28 * 9/5 + 32"}
  📋 执行结果: {"expression": "28 * 9/5 + 32", "result": 82.4}

最终回复: 现在是 2026年7月27日 15:30。28°C 转换为华氏度是 82.4°F。
```

## 最佳实践

1. **工具描述要清晰**：模型根据 description 决定何时调用工具
2. **参数类型要准确**：使用 JSON Schema 正确定义参数类型
3. **处理未知工具**：在工具注册表中处理不存在的工具名
4. **限制循环次数**：防止模型无限调用工具
5. **错误处理**：工具执行失败时返回错误信息，让模型知道发生了什么

## 常见问题

**Q: 模型不调用工具怎么办？**
A: 检查工具描述是否清晰，或使用 `tool_choice="required"` 强制调用。

**Q: 模型调用了错误的工具？**
A: 优化工具描述，使其更准确地区分不同工具的用途。

**Q: 工具参数格式错误？**
A: 确保 parameters 的 JSON Schema 正确，特别是 required 字段。
