"""Example 4 · Tool Calling (single call + multi-turn tool loop).

Requires server started with:
  --tool-call-parser hy_v3 --reasoning-parser hy_v3 --enable-auto-tool-choice
Run:  python tool_calling.py
"""
import os
import json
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


def get_weather(city: str) -> str:
    return f"{city} 今天晴，28°C，微风。"


messages = [{"role": "user", "content": "北京天气怎么样？"}]
for _ in range(5):
    resp = client.chat.completions.create(
        model=MODEL, messages=messages, tools=tools,
        temperature=0.9,
        extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}},
    )
    msg = resp.choices[0].message
    messages.append(msg)

    if not msg.tool_calls:
        print("最终回答：", msg.content)
        break

    for call in msg.tool_calls:
        args = json.loads(call.function.arguments)
        result = get_weather(**args)
        print(f"[调用工具] {call.function.name}({args}) -> {result}")
        messages.append({
            "role": "tool",
            "tool_call_id": call.id,
            "content": result,
        })
