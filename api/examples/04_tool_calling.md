# 04 Tool Calling：一次调用与多轮工具循环

源码：[04_tool_calling.py](04_tool_calling.py)

## 运行

```bash
python api/examples/04_tool_calling.py
```

示例中的天气函数使用确定性的本地演示数据，不访问第三方天气服务。

## 完整请求

```python
response = client.chat.completions.create(
    model=settings.model,
    messages=messages,
    tools=WEATHER_TOOLS,
    tool_choice="auto",
    temperature=0.9,
    top_p=1.0,
    max_tokens=4096,
    extra_body=reasoning_extra_body("high", settings.provider),
)
```

模型返回工具调用后，脚本执行白名单中的函数，并回填：

```python
messages.append(assistant_message_with_reasoning_and_tool_calls)
messages.append({
    "role": "tool",
    "tool_call_id": tool_call.id,
    "content": json.dumps(tool_result, ensure_ascii=False),
})
```

然后发送下一轮完整请求，直到模型给出最终回答。

## 响应解析

脚本保留完整 assistant message，包括 `content`、`reasoning_content` 和 `tool_calls`。工具参数使用 `json.loads`，只允许调用显式注册的函数。未知工具、非法 JSON 和工具执行异常会转化为结构化错误传回模型。`max_rounds` 防止无限工具循环。

## 示例输出

以下为格式示例：

```text
Round 1:
  get_weather({"location":"广州"})
  get_weather({"location":"北京"})

Tool results:
  广州: 30°C, 晴
  北京: 27°C, 多云

Final:
  广州温度更高；若希望较凉爽的户外活动环境，可以考虑北京。
```
