# Example 04：Tool Calling（一次调用 + 多轮工具循环）

> 来源：[TokenHub 官方文档](https://cloud.tencent.com/document/product/1823/132252)

---

## 说明

通过 `tools` 定义模型可调用的函数列表，模型在判断需要调用工具时返回 `tool_calls`；业务执行后将结果以 `role: "tool"` 消息回填，模型据此生成最终回答。

---

## cURL

```bash
curl -X POST 'https://tokenhub.tencentmaas.com/v1/chat/completions' \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer YOUR_API_KEY' \
  -d '{
    "model": "hy3",
    "messages": [
      {"role": "user", "content": "深圳今天天气怎么样？"}
    ],
    "tools": [{
      "type": "function",
      "function": {
        "name": "get_weather",
        "description": "获取指定城市的当前天气信息",
        "parameters": {
          "type": "object",
          "properties": {
            "city": {"type": "string", "description": "城市名称，例如：北京"}
          },
          "required": ["city"]
        }
      }
    }],
    "tool_choice": "auto"
  }'
```

### 模型决定调用工具时的响应

```json
{
  "id": "REPLACED_ID",
  "object": "chat.completion",
  "model": "hy3",
  "created": 1775146513,
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "我来帮你查询深圳今天的天气情况。",
        "tool_calls": [               // ← 模型决定调用的工具列表
          {
            "id": "REPLACED_ID",       // 本次调用的唯一 ID（回填时用）
            "type": "function",
            "function": {
              "name": "get_weather",   // 调用哪个工具
              "arguments": "{\"city\": \"深圳\"}"  // 传什么参数（JSON 字符串）
            }
          }
        ]
      },
      "finish_reason": "tool_calls"    // ← 注意：不是 stop，表示“在等工具结果”
    }
  ],
  "usage": {
    "prompt_tokens": 208,
    "completion_tokens": 28,
    "total_tokens": 236
  }
}
```

关键字段：
- 工具名：`choices[0].message.tool_calls[0].function.name`
- 参数：`choices[0].message.tool_calls[0].function.arguments`
- 调用 ID：`choices[0].message.tool_calls[0].id`（回填时需要）
- 结束标志：`finish_reason == "tool_calls"`（表示还没说完，在等工具）

### 回填工具执行结果继续对话

```json
{
  "model": "hy3",
  "messages": [
    {"role": "user", "content": "深圳今天天气怎么样？"},
    {
      "role": "assistant",
      "content": "我来帮您查询深圳今天的天气情况。",
      "tool_calls": [{
          "id": "REPLACED_ID",
          "type": "function",
          "function": {"name": "get_weather", "arguments": "{\"city\": \"深圳\"}"}
        }]
    },
    {
      "role": "tool",
      "tool_call_id": "REPLACED_ID",
      "content": "{\"temperature\":28,\"weather\":\"晴\",\"humidity\":\"65%\"}"
    }
  ]
}
```

---

## Python

```python
from openai import OpenAI

client = OpenAI(
    api_key="YOUR_API_KEY",
    base_url="https://tokenhub.tencentmaas.com/v1",
)

tools = [{
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "获取指定城市的当前天气信息",
        "parameters": {
            "type": "object",
            "properties": {"city": {"type": "string", "description": "城市名称，例如：北京"}},
            "required": ["city"],
        },
    },
}]

response = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "深圳今天天气怎么样？"}],
    tools=tools,
    tool_choice="auto",
)
print(response.choices[0].message)
```

---

## 注意

- 在 `reasoning_effort=low/high` 的慢思考模式下进行工具调用，每一轮请求都需要回填历史 `reasoning_content`，以获取最佳效果。

---

## 示例输出

```
【第 1 轮响应】
content: 
tool_calls: [ChatCompletionMessageFunctionToolCall(id='chatcmpl-tool-fc3a5e562fbf4f76a5ce8dae05975ad4', function=Function(arguments='{"city": "深圳"}', name='get_weather'), type='function')]
finish_reason: tool_calls

【工具执行】get_weather({'city': '深圳'}) -> {"temperature": 28, "weather": "晴", "humidity": "65%"}

【第 2 轮最终回答】
深圳今天的天气情况如下：

- 天气：晴 ☀️
- 气温：28°C
- 湿度：65%

整体天气不错，比较温暖舒适，适合外出活动，不过注意防晒和适当补水哦～
finish_reason: stop
```
