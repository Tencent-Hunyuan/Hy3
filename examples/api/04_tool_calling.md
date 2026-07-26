# 04 — Tool calling（一次调用与多轮循环）

完整代码：[04_tool_calling.py](04_tool_calling.py)

## 运行

```bash
python examples/api/04_tool_calling.py
```

示例工具返回固定演示数据，不访问真实天气或时间服务。

## 完整初始请求

```json
{
  "model": "hy3",
  "messages": [
    {"role": "user", "content": "查询深圳天气。"}
  ],
  "tools": [
    {
      "type": "function",
      "function": {
        "name": "get_weather",
        "description": "查询指定城市的示例天气数据",
        "parameters": {
          "type": "object",
          "properties": {
            "city": {"type": "string", "description": "城市名"}
          },
          "required": ["city"],
          "additionalProperties": false
        }
      }
    },
    {
      "type": "function",
      "function": {
        "name": "get_local_time",
        "description": "查询指定城市的示例本地时间",
        "parameters": {
          "type": "object",
          "properties": {
            "city": {"type": "string", "description": "城市名"}
          },
          "required": ["city"],
          "additionalProperties": false
        }
      }
    }
  ],
  "tool_choice": {
    "type": "function",
    "function": {"name": "get_weather"}
  },
  "parallel_tool_calls": false,
  "temperature": 0.9,
  "top_p": 1.0,
  "max_tokens": 256
}
```

## 工具调用响应解析

```json
{
  "choices": [{
    "message": {
      "role": "assistant",
      "content": null,
      "tool_calls": [{
        "id": "call_example",
        "type": "function",
        "function": {
          "name": "get_weather",
          "arguments": "{\"city\":\"深圳\"}"
        }
      }]
    },
    "finish_reason": "tool_calls"
  }]
}
```

`function.arguments` 是 JSON 字符串，不是已经校验过的 Python 对象。脚本会处理非法 JSON、未知工具和参数错误：

```python
for call in message.tool_calls or []:
    arguments = json.loads(call.function.arguments)
    result = FUNCTIONS[call.function.name](**arguments)
```

不同 OpenAI-compatible 网关对 `finish_reason` 和 `parallel_tool_calls` 的处理可能略有差异：即使 `finish_reason` 为 `stop`，响应仍可能包含 `message.tool_calls`；即使请求了串行工具调用，也应能安全处理多个调用。因此示例以 `message.tool_calls` 是否为空决定是否执行工具，而不只依赖 `finish_reason`。

## 回传工具结果

下一次请求必须同时包含模型原始的 `assistant.tool_calls` 消息，以及匹配 `tool_call_id` 的工具消息：

```json
{
  "model": "hy3",
  "messages": [
    {"role": "user", "content": "查询深圳天气。"},
    {
      "role": "assistant",
      "content": null,
      "tool_calls": [{
        "id": "call_example",
        "type": "function",
        "function": {
          "name": "get_weather",
          "arguments": "{\"city\":\"深圳\"}"
        }
      }]
    },
    {
      "role": "tool",
      "tool_call_id": "call_example",
      "content": "{\"ok\":true,\"result\":{\"city\":\"深圳\",\"temperature_c\":26,\"condition\":\"晴（示例数据）\"}}"
    }
  ],
  "tools": [
    {
      "type": "function",
      "function": {
        "name": "get_weather",
        "description": "查询指定城市的示例天气数据",
        "parameters": {
          "type": "object",
          "properties": {
            "city": {"type": "string", "description": "城市名"}
          },
          "required": ["city"],
          "additionalProperties": false
        }
      }
    },
    {
      "type": "function",
      "function": {
        "name": "get_local_time",
        "description": "查询指定城市的示例本地时间",
        "parameters": {
          "type": "object",
          "properties": {
            "city": {"type": "string", "description": "城市名"}
          },
          "required": ["city"],
          "additionalProperties": false
        }
      }
    }
  ],
  "tool_choice": "auto"
}
```

脚本的多轮循环每轮都检查 `tool_calls`，逐个执行并回传结果；没有工具调用时打印最终文本，超过 5 轮则失败退出，防止无限循环。

## 示例输出

```text
=== one tool-call response ===
id: call_example
name: get_weather
arguments: {"city":"深圳"}

=== multi-round tool loop ===
round=1, finish_reason=tool_calls, tool_calls=1
execute get_weather: {"ok": true, "result": {"city": "深圳", "temperature_c": 26, "condition": "晴（示例数据）"}}
round=2, finish_reason=tool_calls, tool_calls=1
execute get_local_time: {"ok": true, "result": {"city": "深圳", "local_time": "14:30", "source": "示例数据"}}
round=3, finish_reason=stop, tool_calls=0
final answer: 深圳当前为晴天、26°C，当地时间 14:30，适合轻装出行并注意防晒。
```
