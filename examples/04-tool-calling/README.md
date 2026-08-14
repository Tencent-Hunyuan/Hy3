# Example 04: Tool Calling

Function Calling（工具调用）示例：单次调用与多轮工具循环。

---

## 覆盖场景

1. **定义工具**：遵循 OpenAI Function Calling 规范定义函数
2. **单次工具调用**：模型决定调用哪个工具并返回参数
3. **多轮工具循环**：执行工具 → 回传结果 → 模型继续推理或回答
4. **强制工具调用**：使用 `tool_choice="required"` 确保模型一定调用工具

---

## 场景一：单次工具调用

### 定义工具

```python
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "获取指定城市的实时天气信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称，如 '北京'、'上海'、'深圳'",
                    },
                },
                "required": ["city"],
            },
        },
    }
]
```

### 请求

```python
response = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "北京今天天气怎么样？"}],
    tools=tools,
    tool_choice="auto",  # 模型自动决定是否调用工具
)
```

### 响应（模型决定调用工具）

```json
{
  "id": "chatcmpl-tool-001",
  "object": "chat.completion",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": null,
        "tool_calls": [
          {
            "id": "call_abc123",
            "type": "function",
            "function": {
              "name": "get_weather",
              "arguments": "{\"city\": \"北京\"}"
            }
          }
        ]
      },
      "finish_reason": "tool_calls"
    }
  ]
}
```

### 示例输出

```
🔧 模型决定调用工具: get_weather
   参数: {"city": "北京"}

📋 执行工具 get_weather("北京")...

📤 工具返回结果:
   {"temperature": 28, "weather": "晴转多云", "humidity": "55%"}
```

---

## 场景二：多轮工具循环

完整的工具循环流程：

```
User → Model(tool_call) → Execute tool → Tool Result → Model(final answer)
```

### 请求

```python
import json

messages = [{"role": "user", "content": "北京和上海的天气怎么样？温度差多少？"}]

# 第一轮：模型返回 tool_calls
response = client.chat.completions.create(
    model="hy3",
    messages=messages,
    tools=tools,
    tool_choice="auto",
)
msg = response.choices[0].message

# 如果模型要调用工具
if msg.tool_calls:
    # 将助手的 tool_call 消息加入历史
    messages.append(msg)

    # 对每个 tool_call 执行工具并添加结果
    for tool_call in msg.tool_calls:
        func_name = tool_call.function.name
        func_args = json.loads(tool_call.function.arguments)

        # 执行实际工具（这里是模拟）
        result = execute_weather_tool(func_args["city"])

        messages.append({
            "role": "tool",
            "tool_call_id": tool_call.id,
            "content": json.dumps(result, ensure_ascii=False),
        })

    # 第二轮：将工具结果送回模型，获取最终回答
    response = client.chat.completions.create(
        model="hy3",
        messages=messages,
        tools=tools,
    )
    print(response.choices[0].message.content)
```

### 示例输出

```
根据查询结果：

- 北京：28°C，晴转多云，湿度 55%
- 上海：32°C，多云，湿度 70%

上海比北京高出 4°C，湿度也较高。建议在上海注意防暑，北京是比较舒适的天气。
```

---

## 场景三：强制工具调用

```python
response = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "你好！"}],
    tools=tools,
    tool_choice="required",  # 强制模型必须调用工具
)
# 即使用户只是打招呼，模型也会构造一个工具调用
```

---

## 关键要点

| 要点 | 说明 |
|:---|:---|
| `tool_choice="auto"` | **推荐默认值**，模型自主判断是否调用工具 |
| `tool_choice="required"` | 强制调用，适用于必须走工具链的场景 |
| `tool_choice="none"` | 禁止工具调用，即使定义了 tools |
| `tool_call_id` | 工具结果回传时必须匹配对应的 tool_call id |
| 多工具定义 | 一次可以定义多个工具，模型会选择最合适的调用 |
| 并行调用 | Hy3 支持单轮调用多个工具（每个 tool_call 一个结果） |
