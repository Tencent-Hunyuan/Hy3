# 04 – Tool Calling（一次调用 + 多轮工具循环）

## 运行

```bash
python tool_calling.py
```

## 完整请求（第一轮）

```json
{
  "model": "hy3",
  "messages": [
    {"role": "user", "content": "先查深圳天气，再计算 17+25，最后用一句话总结。"}
  ],
  "tools": [
    {
      "type": "function",
      "function": {
        "name": "get_weather",
        "description": "查询指定城市的当前天气",
        "parameters": {
          "type": "object",
          "properties": {
            "city": {"type": "string", "description": "城市名，例如：深圳、北京"}
          },
          "required": ["city"]
        }
      }
    },
    {
      "type": "function",
      "function": {
        "name": "add",
        "description": "计算两个整数之和",
        "parameters": {
          "type": "object",
          "properties": {
            "a": {"type": "integer"},
            "b": {"type": "integer"}
          },
          "required": ["a", "b"]
        }
      }
    }
  ],
  "tool_choice": "auto",
  "temperature": 0.9
}
```

## 响应解析

当模型决定调用工具时：

| 字段 | 含义 |
|:---|:---|
| `finish_reason` | `tool_calls` |
| `message.tool_calls[].id` | 工具调用 ID，回填时必需 |
| `message.tool_calls[].function.name` | 函数名 |
| `message.tool_calls[].function.arguments` | **JSON 字符串**，需 `json.loads` |
| `message.reasoning_content` | 慢思考时的思维链（如有） |

业务侧执行工具后，追加：

1. 完整 `assistant` 消息（含 `tool_calls`，建议保留 `reasoning_content`）
2. 一条或多条 `{"role":"tool","tool_call_id":"...","content":"..."}`

再请求模型，直到 `finish_reason == "stop"` 且无 `tool_calls`。

## 示例输出

```text
--- Round 1 response ---
finish_reason: tool_calls
tool_calls[0]: id=call_xxx name=get_weather args={"city": "深圳"}
tool exec get_weather -> {"city": "深圳", "weather": "多云", "temperature_c": "7~13"}

--- Round 2 response ---
finish_reason: tool_calls
tool_calls[0]: id=call_yyy name=add args={"a": 17, "b": 25}
tool exec add -> 42

--- Round 3 response ---
finish_reason: stop
content:
深圳今天多云、气温约 7~13℃；另外 17+25=42。
```
