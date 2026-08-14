"""
Hy3 API Example 04: Tool Calling (Function Calling)

This script demonstrates:
  1. Single tool call: model decides to call a tool and returns parameters
  2. Multi-turn tool loop: execute tool → return result → model responds
  3. Forced tool choice: using tool_choice="required"

Prerequisites:
  pip install openai
  A valid Hy3 API key. See quickstart.md for setup instructions.
"""

import json
import time
from typing import Any
from openai import OpenAI


def create_client() -> OpenAI:
    """Create and return an OpenAI client configured for Hy3."""
    return OpenAI(
        base_url="https://tokenhub.tencentmaas.com/v1",
        api_key="YOUR_API_KEY",
    )


def print_separator(title: str) -> None:
    """Print a formatted section separator."""
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}")


# =============================================================================
# Tool Definitions (following OpenAI Function Calling spec)
# =============================================================================

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "获取指定城市的实时天气信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称，如 '北京'、'上海'、'深圳'",
                    },
                },
                "required": ["city"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "执行数学计算，支持四则运算",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "数学表达式，如 '2+3*4'、'(10-2)/3'",
                    },
                },
                "required": ["expression"],
            },
        },
    },
]


# =============================================================================
# Tool Implementations (mock — replace with real logic)
# =============================================================================

def get_weather(city: str) -> dict[str, Any]:
    """Mock weather tool. Replace with real API call."""
    # In production: call a real weather API here
    weather_db = {
        "北京": {"temperature": 28, "weather": "晴转多云", "humidity": "55%"},
        "上海": {"temperature": 32, "weather": "多云", "humidity": "70%"},
        "深圳": {"temperature": 30, "weather": "雷阵雨", "humidity": "80%"},
        "广州": {"temperature": 31, "weather": "阵雨", "humidity": "75%"},
    }
    return weather_db.get(city, {"temperature": 25, "weather": "未知", "humidity": "N/A"})


def calculate(expression: str) -> dict[str, Any]:
    """Safe calculate tool using eval with limited namespace."""
    try:
        # Use a restricted eval for safety (production: use a proper parser)
        result = eval(expression, {"__builtins__": {}}, {})
        return {"expression": expression, "result": result}
    except Exception as e:
        return {"expression": expression, "error": str(e)}


def execute_tool(tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Dispatch to the correct tool implementation."""
    if tool_name == "get_weather":
        return get_weather(arguments["city"])
    elif tool_name == "calculate":
        return calculate(arguments["expression"])
    else:
        return {"error": f"Unknown tool: {tool_name}"}


# =============================================================================
# 1. Single Tool Call
# =============================================================================

def single_tool_call(client: OpenAI) -> None:
    """Demonstrate a single tool call where the model decides to invoke a tool."""
    print_separator("1. Single Tool Call")

    response = client.chat.completions.create(
        model="hy3",
        messages=[
            {"role": "user", "content": "北京今天天气怎么样？"},
        ],
        tools=TOOLS,
        tool_choice="auto",
    )

    message = response.choices[0].message
    finish_reason = response.choices[0].finish_reason

    print(f"Finish reason: {finish_reason}")

    if message.tool_calls:
        for tc in message.tool_calls:
            func_name = tc.function.name
            func_args = tc.function.arguments

            print(f"\n🔧 模型调用工具: {func_name}")
            print(f"   参数: {func_args}")

            # Execute the tool
            args_dict = json.loads(func_args)
            result = execute_tool(func_name, args_dict)
            print(f"   结果: {json.dumps(result, ensure_ascii=False)}")
    else:
        print(f"模型直接回复 (未调用工具):")
        print(f"   {message.content[:200]}...")


# =============================================================================
# 2. Multi-Turn Tool Loop
# =============================================================================

def multi_turn_tool_loop(client: OpenAI) -> None:
    """Demonstrate a full multi-turn tool calling loop."""
    print_separator("2. Multi-Turn Tool Loop")

    # --- Turn 1: User asks a question that requires tools ---
    messages = [
        {
            "role": "user",
            "content": "请帮我查一下北京和上海的天气，然后计算北京温度加上海温度等于多少？",
        },
    ]
    print(f"\n👤 User: {messages[0]['content']}")

    response = client.chat.completions.create(
        model="hy3",
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",
    )
    assistant_msg = response.choices[0].message

    # --- Process tool calls ---
    if assistant_msg.tool_calls:
        print(f"\n🔧 模型发起 {len(assistant_msg.tool_calls)} 个工具调用:")

        # Add assistant's tool_call message to history
        messages.append(assistant_msg)

        tool_results = {}
        for tc in assistant_msg.tool_calls:
            func_name = tc.function.name
            func_args = json.loads(tc.function.arguments)
            print(f"   - {func_name}({func_args})")

            result = execute_tool(func_name, func_args)
            tool_results[func_name] = result

            # Add tool result to messages
            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": json.dumps(result, ensure_ascii=False),
            })

        print(f"\n📋 工具返回结果:")
        for name, result in tool_results.items():
            print(f"   {name}: {json.dumps(result, ensure_ascii=False)}")

        # --- Turn 2: Send tool results back for final answer ---
        print(f"\n⏳ 将工具结果送回模型...")
        response = client.chat.completions.create(
            model="hy3",
            messages=messages,
            tools=TOOLS,
            temperature=0.9,
        )
        final_answer = response.choices[0].message.content

        print(f"\n🤖 Assistant (最终回答):")
        print(f"   {final_answer}")

        # Check if model wants to call more tools (multi-step reasoning)
        if response.choices[0].finish_reason == "tool_calls":
            print(f"\n⚠️  模型需要更多工具调用（多步推理场景）")
    else:
        print(f"\n🤖 Assistant (直接回答): {assistant_msg.content}")


# =============================================================================
# 3. Forced Tool Choice
# =============================================================================

def forced_tool_choice(client: OpenAI) -> None:
    """Demonstrate forced tool calling with tool_choice='required'."""
    print_separator("3. Forced Tool Choice (tool_choice='required')")

    response = client.chat.completions.create(
        model="hy3",
        messages=[
            {"role": "user", "content": "你好！帮我算一下 123 * 456。"},
        ],
        tools=TOOLS,
        tool_choice="required",  # Force the model to call a tool
    )

    message = response.choices[0].message

    if message.tool_calls:
        for tc in message.tool_calls:
            print(f"🔧 强制调用工具: {tc.function.name}")
            print(f"   参数: {tc.function.arguments}")

            # Execute and display result
            args_dict = json.loads(tc.function.arguments)
            result = execute_tool(tc.function.name, args_dict)
            print(f"   结果: {json.dumps(result, ensure_ascii=False)}")


# =============================================================================
# Main
# =============================================================================

if __name__ == "__main__":
    client = create_client()
    print("Hy3 API Example 04: Tool Calling")
    print(f"Server: {client.base_url}")
    print(f"Available tools: {[t['function']['name'] for t in TOOLS]}")

    single_tool_call(client)

    time.sleep(0.5)
    multi_turn_tool_loop(client)

    time.sleep(0.5)
    forced_tool_choice(client)

    print_separator("Done")
    print("All tool calling scenarios completed successfully.")
