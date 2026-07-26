# Example 4 · Tool Calling（一次调用 + 多轮工具循环）

**目标**：让 Hy3 调用外部函数（如天气查询），并通过「工具循环」完成多步任务。

> 前置：本地自部署需开启 `--tool-call-parser hy_v3 --enable-auto-tool-choice`（见仓库 README），否则模型不会返回 `tool_calls`。**TokenHub 托管端点已原生支持 Function Calling**，无需额外配置即可直接调用。

## 完整请求（Python）— 多轮工具循环

```python
import os, json
from openai import OpenAI

client = OpenAI(
    base_url=os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
    api_key=os.getenv("HY3_API_KEY", "EMPTY"),
)
MODEL = os.getenv("HY3_MODEL", "hy3")

tools = [{
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "查询某城市天气",
        "parameters": {
            "type": "object",
            "properties": {"city": {"type": "string"}},
            "required": ["city"],
        },
    },
}]

def get_weather(city):
    return f"{city} 今天晴，28°C，微风。"

messages = [{"role": "user", "content": "北京天气怎么样？"}]
for _ in range(5):  # 最多 5 轮工具循环
    resp = client.chat.completions.create(
        model=MODEL, messages=messages, tools=tools,
        temperature=0.9,
        extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}},
    )
    msg = resp.choices[0].message
    messages.append(msg)  # 把 assistant 消息(含 tool_calls)原样加回

    if not msg.tool_calls:           # 模型不再调用工具 → 直接回答
        print("最终回答：", msg.content)
        break

    for call in msg.tool_calls:      # 执行每个工具调用
        args = json.loads(call.function.arguments)
        result = get_weather(**args)
        messages.append({
            "role": "tool",
            "tool_call_id": call.id,
            "content": result,
        })
```

## 响应解析

第一次返回（`finish_reason == "tool_calls"`）：

```json
{
  "choices": [{
    "message": {
      "role": "assistant",
      "content": null,
      "tool_calls": [{
        "id": "call_abc",
        "type": "function",
        "function": {"name": "get_weather", "arguments": "{\"city\":\"北京\"}"}
      }]
    },
    "finish_reason": "tool_calls"
  }]
}
```

第二次（注入 `role: "tool"` 结果后）返回最终自然语言回答，`finish_reason == "stop"`。

## 示例输出

```text
[调用工具] get_weather({'city': '北京'}) -> 北京 今天晴，28°C，微风。
最终回答： 北京今天天气晴朗，气温 28°C，微风。
```

> 要点：工具循环 = 「模型请求调用 → 你执行并把结果以 `role:tool` 回传 → 模型继续」，直到不再出现 `tool_calls`。
