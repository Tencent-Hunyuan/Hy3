# 04 · Tool calling（一次调用与多轮工具循环）

[返回索引](./README.md) · [查看脚本](./04_tool_calling.py)

脚本中的天气数据是明确标注的本地演示数据，不访问网络。生产环境应替换为真实数据源，并继续保留白名单和参数校验。

## 完整请求（首次调用）

```python
{
    "model": config.model,
    "messages": [{
        "role": "user",
        "content": "请查询深圳和北京的天气，再用一句话比较。天气工具返回的是演示数据。",
    }],
    "tools": [{
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询指定城市的演示天气数据。",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名称，例如深圳。"}
                },
                "required": ["city"],
                "additionalProperties": False,
            },
        },
    }],
    "tool_choice": "auto",
    "temperature": 0.9,
    "top_p": 1.0,
    "max_tokens": 1024,
    "extra_body": reasoning_extra_body(config, enabled=True, effort="low"),
}
```

## 完整响应解析与回填

模型需要工具时会返回：

```json
{
  "choices": [{
    "message": {
      "role": "assistant",
      "content": null,
      "reasoning_content": "需要查询两个城市。",
      "tool_calls": [{
        "id": "call_1",
        "type": "function",
        "function": {"name": "get_weather", "arguments": "{\"city\":\"深圳\"}"}
      }]
    },
    "finish_reason": "tool_calls"
  }]
}
```

应用必须：

1. 原样回填 assistant 的 `content`、`reasoning_content` 和 `tool_calls`；
2. 只允许白名单工具，解析 JSON 并校验字段；
3. 执行工具后追加与 call id 对应的消息：

```json
{
  "role": "tool",
  "tool_call_id": "call_1",
  "content": "{\"city\":\"深圳\",\"temperature_c\":28,\"condition\":\"晴（演示数据）\"}"
}
```

4. 带完整历史再次调用，直到 assistant 不再返回 tool calls。

脚本允许并行 tool calls，也允许模型分多轮调用，但最多 6 轮，防止无限循环。未知工具、非法 JSON 或多余参数都会立即拒绝。

## 运行

本地 vLLM 需使用仓库 README 中的 `--tool-call-parser hy_v3 --enable-auto-tool-choice`。

```bash
python examples/api/04_tool_calling.py
```

## 示例输出

```text
Round 1 assistant response:
{"tool_calls":[
  {"id":"call_1","function":{"name":"get_weather","arguments":"{\"city\":\"深圳\"}"}},
  {"id":"call_2","function":{"name":"get_weather","arguments":"{\"city\":\"北京\"}"}}
],"finish_reason":"tool_calls"}

Local tool result:
{"role":"tool","tool_call_id":"call_1","content":"{\"city\":\"深圳\",\"temperature_c\":28,\"condition\":\"晴（演示数据）\"}"}

Final answer: 演示数据中，深圳和北京均为 28°C 晴天，两地没有温度差异。
```
