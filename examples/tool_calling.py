"""
Hy3 API - Example 4: Tool Calling (single call + multi-turn tool loop)

Notes (from repo README / deployment guide):
  - Hy3 supports tool / function calling. The serving framework must enable it:
      vLLM : --enable-auto-tool-choice --tool-call-parser hy_v3
      SGLang: --tool-call-parser hunyuan
  - The model returns tool calls in `message.tool_calls`. You execute them,
    feed results back as `role="tool"`, and continue the loop until the model
    stops requesting tools and returns a final answer.
"""

import os
import json
from openai import OpenAI

BASE_URL = os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1")
API_KEY = os.getenv("HY3_API_KEY", "EMPTY")
MODEL = "hy3"

client = OpenAI(base_url=BASE_URL, api_key=API_KEY)


# --- mock tools (no real network calls) ---
def get_weather(city: str) -> str:
    return json.dumps({"city": city, "temp_c": 21, "condition": "partly cloudy"})


def calculator(expression: str) -> str:
    # Demo-only safe-ish eval; never use raw eval on untrusted input.
    try:
        return str(eval(expression, {"__builtins__": {}}, {}))
    except Exception as e:  # noqa: BLE001
        return f"error: {e}"


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get current weather for a given city",
            "parameters": {
                "type": "object",
                "properties": {"city": {"type": "string"}},
                "required": ["city"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": "Evaluate a basic arithmetic expression",
            "parameters": {
                "type": "object",
                "properties": {"expression": {"type": "string"}},
                "required": ["expression"],
            },
        },
    },
]

TOOL_IMPL = {"get_weather": get_weather, "calculator": calculator}


def run_agent(user_question: str) -> str:
    messages = [{"role": "user", "content": user_question}]

    # multi-turn tool loop: keep going while the model requests a tool
    while True:
        resp = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            temperature=0.9,
            top_p=1.0,
        )
        msg = resp.choices[0].message

        # no tool call -> this is the final natural-language answer
        if not msg.tool_calls:
            return msg.content

        # echo the assistant message as a plain dict (must keep tool_calls) so
        # the next request stays JSON-serializable and valid
        messages.append({
            "role": "assistant",
            "content": msg.content,
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in msg.tool_calls
            ],
        })
        for call in msg.tool_calls:
            name = call.function.name
            args = json.loads(call.function.arguments)
            print(f"  -> tool call: {name}({args})")
            result = TOOL_IMPL[name](**args)
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": result,
                }
            )


if __name__ == "__main__":
    q = "北京现在天气怎么样？另外帮我算一下 123 * 456 等于多少。"
    print("Q:", q)
    answer = run_agent(q)
    print("A:", answer)


"""
Sample output
=============

Q: 北京现在天气怎么样？另外帮我算一下 123 * 456 等于多少。
  -> tool call: get_weather({'city': '北京'})
  -> tool call: calculator({'expression': '123 * 456'})
A: 北京当前天气为局部多云，气温 21°C；另外 123 × 456 = 56088。
"""
