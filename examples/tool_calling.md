# Tool calling

演示一次工具请求，以及执行工具后把结果发回模型的多轮循环：

```bash
python -m pip install --upgrade openai
python examples/tool_calling.py
```

请求包含 OpenAI 兼容的函数定义：

```json
{"model":"hy3","messages":[{"role":"user","content":"北京现在天气怎么样？"}],"tools":[{"type":"function","function":{"name":"get_weather","description":"查询城市当前天气。","parameters":{"type":"object","properties":{"city":{"type":"string"}},"required":["city"]}}}],"tool_choice":"auto"}
```

解析 `response.choices[0].message.tool_calls`，对每个调用读取 `id`、`function.name` 和 JSON 字符串 `function.arguments`。应用执行工具后追加 assistant 消息和：

```json
{"role":"tool","tool_call_id":"call_...","content":"{\"city\":\"北京\",\"condition\":\"晴\",\"temperature_c\":26}"}
```

重复请求直到没有 `tool_calls`，再读取 `message.content`。生产代码应校验参数、限制循环次数，并将工具错误作为结构化结果返回。

示例输出：

```text
one-shot tool_calls: [... name='get_weather' ...]
final answer: 北京今天晴，26°C，建议穿轻薄长袖，外出可备一件薄外套。
```
