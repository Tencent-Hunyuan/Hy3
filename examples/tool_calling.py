"""Hy3 tool calling: execute one local function and continue the conversation."""
import json
import os
from openai import OpenAI

client = OpenAI(api_key=os.environ["HY3_API_KEY"], base_url="https://tokenhub.tencentmaas.com/v1")
tools = [{"type": "function", "function": {
    "name": "get_weather", "description": "Get the weather for a city",
    "parameters": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]},
}}]
messages = [{"role": "user", "content": "What is the weather in Beijing today?"}]

while True:
    response = client.chat.completions.create(model="hy3", messages=messages, tools=tools, temperature=0.2)
    message = response.choices[0].message
    assistant_message = {"role": "assistant", "content": message.content}
    if message.tool_calls:
        assistant_message["tool_calls"] = [call.model_dump() for call in message.tool_calls]
    messages.append(assistant_message)
    if not message.tool_calls:
        print("final:", message.content)
        print("finish_reason:", response.choices[0].finish_reason)
        break
    for call in message.tool_calls:
        arguments = json.loads(call.function.arguments)
        # Replace this stub with your real weather service.
        result = {"city": arguments["city"], "condition": "sunny", "temperature_c": 22}
        messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result)})

# Example output:
# final: Beijing is sunny today, around 22 C.
# finish_reason: stop
