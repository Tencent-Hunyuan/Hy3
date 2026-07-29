# 04 工具调用：一次调用与多轮循环

代码：[04_tool_calling.py](04_tool_calling.py)

## 运行

```bash
python examples/api/04_tool_calling.py
python examples/api/04_tool_calling.py --demo
```

## 完整请求

```python
response = client.chat.completions.create(
    model=config.model,
    messages=messages,
    tools=TOOLS,
    tool_choice="auto",
    parallel_tool_calls=False,
    max_tokens=512,
    extra_body={"thinking": {"type": "disabled"}},
)
```

`TOOLS` 中声明 `calculate_dilution(stock_mm, target_um, final_volume_ml)` 的 JSON Schema；
完整定义见脚本。模型只返回调用意图，不能替代本地数值计算。

## 完整工具循环

```python
for _ in range(4):
    message = response.model_dump(exclude_none=True)["choices"][0]["message"]
    messages.append(message)
    tool_calls = message.get("tool_calls") or []
    if not tool_calls:
        return message.get("content", "")

    for call in tool_calls:
        result = dispatch(
            call["function"]["name"],
            call["function"]["arguments"],
        )
        messages.append(
            {
                "role": "tool",
                "tool_call_id": call["id"],
                "content": json.dumps(result, ensure_ascii=False),
            }
        )
    response = client.chat.completions.create(...)
raise RuntimeError("工具循环超过最大轮数")
```

脚本还执行三项本地校验：工具名白名单、JSON 参数集合严格匹配、数值必须为正。不要把
模型生成的函数名、路径或 shell 命令直接执行。

## 示例输出

```json
{
  "answer": "需要加入 5.0 µL 的 10 mM 储备液，再补足溶剂至 2 mL。",
  "tool_trace": [
    {
      "tool": "calculate_dilution",
      "arguments": {
        "stock_mm": 10,
        "target_um": 25,
        "final_volume_ml": 2
      },
      "result": {
        "stock_volume_ul": 5.0,
        "final_volume_ml": 2
      }
    }
  ]
}
```
