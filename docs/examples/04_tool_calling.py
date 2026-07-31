"""Example 04: Tool Calling（一次调用 + 多轮工具循环）"""
import json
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

# 第 1 轮：发送请求
response = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "深圳今天天气怎么样？"}],
    tools=tools,
    tool_choice="auto",
)

msg = response.choices[0].message
print("【第 1 轮响应】")
print(f"content: {msg.content}")
print(f"tool_calls: {msg.tool_calls}")
print(f"finish_reason: {response.choices[0].finish_reason}")
print()

# 第 2 轮：回填工具结果
if msg.tool_calls:
    tool_call = msg.tool_calls[0]
    # 模拟工具执行（实际项目中这里调用真实 API）
    fake_result = json.dumps({"temperature": 28, "weather": "晴", "humidity": "65%"})

    response2 = client.chat.completions.create(
        model="hy3",
        messages=[
            {"role": "user", "content": "深圳今天天气怎么样？"},
            {"role": "assistant", "content": msg.content, "tool_calls": [tool_call.model_dump()]},
            {"role": "tool", "tool_call_id": tool_call.id, "content": fake_result},
        ],
        tools=tools,
        tool_choice="auto",
    )
    print("【第 2 轮响应（最终回答）】")
    print(response2.choices[0].message.content)
