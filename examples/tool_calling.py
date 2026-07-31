"""One-shot and multi-turn tool calling with Hy3.

Run from the repository root:
    python examples/tool_calling.py
"""

import json
import os
from openai import OpenAI

client = OpenAI(
    base_url=os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
    api_key=os.getenv("HY3_API_KEY", "EMPTY"),
)
model = os.getenv("HY3_MODEL", "hy3")
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询城市当前天气。",
            "parameters": {
                "type": "object",
                "properties": {"city": {"type": "string"}},
                "required": ["city"],
                "additionalProperties": False,
            },
        },
    }
]

def request(messages):
    return client.chat.completions.create(
        model=model,
        messages=messages,
        tools=tools,
        tool_choice="auto",
        temperature=0.2,
        top_p=1.0,
        max_tokens=256,
        extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}},
    )


def execute_tool(name, arguments):
    if name != "get_weather":
        raise ValueError(f"Unsupported tool: {name}")
    city = arguments["city"]
    # Replace this stub with your service call and validate arguments first.
    return {"city": city, "condition": "晴", "temperature_c": 26}

# One call: inspect and print the model's tool request.
first = request([{"role": "user", "content": "北京现在天气怎么样？"}])
first_message = first.choices[0].message
print("one-shot tool_calls:", first_message.tool_calls)

# Multi-turn loop: send the tool result back until the model returns content.
messages = [{"role": "user", "content": "北京现在天气怎么样？请给出穿衣建议。"}]
for _ in range(3):
    response = request(messages)
    message = response.choices[0].message
    messages.append(message.model_dump(exclude_none=True))
    if not message.tool_calls:
        print("final answer:", message.content)
        break
    for tool_call in message.tool_calls:
        arguments = json.loads(tool_call.function.arguments)
        result = execute_tool(tool_call.function.name, arguments)
        messages.append({
            "role": "tool",
            "tool_call_id": tool_call.id,
            "content": json.dumps(result, ensure_ascii=False),
        })
else:
    raise RuntimeError("Tool loop exceeded its maximum number of turns")

# Example output (tool arguments and wording vary):
# one-shot tool_calls: [ChatCompletionMessageToolCall(... name='get_weather' ...)]
# final answer: 北京今天晴，26°C，建议穿轻薄长袖，外出可备一件薄外套。
