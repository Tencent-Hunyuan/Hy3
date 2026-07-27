"""
Example 04: Tool Calling — 单次调用 + 多轮工具循环

本示例展示 Hy3 API 的工具调用（Function Calling）能力：
1. 定义工具：声明可用的函数工具
2. 单次工具调用：模型决定调用哪个工具
3. 多轮工具循环：模型可能连续调用多个工具
4. 强制工具调用：通过 tool_choice 控制

运行前确保 vLLM/SGLang 服务已启动，并启用了工具调用：
    vllm serve ... --tool-call-parser hy_v3 --enable-auto-tool-choice

运行：
    python 04_tool_calling.py
"""

import json
import math
from datetime import datetime

from openai import OpenAI

# ============================================================
# 配置
# ============================================================
BASE_URL = "http://127.0.0.1:8000/v1"
API_KEY = "EMPTY"
MODEL = "hy3"

client = OpenAI(base_url=BASE_URL, api_key=API_KEY)


# ============================================================
# 工具定义
# ============================================================

# 工具 1: 获取天气
def get_weather(location: str, unit: str = "celsius") -> dict:
    """模拟获取天气信息。"""
    # 实际应用中这里会调用天气 API
    weather_data = {
        "北京": {"temp": 28, "condition": "晴", "humidity": 45},
        "上海": {"temp": 32, "condition": "多云", "humidity": 72},
        "深圳": {"temp": 35, "condition": "阵雨", "humidity": 85},
    }
    data = weather_data.get(location, {"temp": 25, "condition": "未知", "humidity": 50})
    if unit == "fahrenheit":
        data["temp"] = data["temp"] * 9 / 5 + 32
    return {
        "location": location,
        "temperature": data["temp"],
        "unit": unit,
        "condition": data["condition"],
        "humidity": data["humidity"],
    }


# 工具 2: 计算器
def calculate(expression: str) -> dict:
    """安全地计算数学表达式。"""
    try:
        # 只允许安全的数学运算
        allowed_names = {
            "abs": abs, "round": round,
            "sin": math.sin, "cos": math.cos, "tan": math.tan,
            "sqrt": math.sqrt, "log": math.log, "pi": math.pi, "e": math.e,
        }
        result = eval(expression, {"__builtins__": {}}, allowed_names)
        return {"expression": expression, "result": result}
    except Exception as e:
        return {"expression": expression, "error": str(e)}


# 工具 3: 获取当前时间
def get_current_time(timezone: str = "Asia/Shanghai") -> dict:
    """获取当前时间。"""
    now = datetime.now()
    return {
        "timezone": timezone,
        "datetime": now.strftime("%Y-%m-%d %H:%M:%S"),
        "timestamp": int(now.timestamp()),
    }


# 工具注册表：name -> function
TOOL_REGISTRY = {
    "get_weather": get_weather,
    "calculate": calculate,
    "get_current_time": get_current_time,
}

# OpenAI 格式的工具定义
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "获取指定城市的天气信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "城市名称，如 北京、上海、深圳",
                    },
                    "unit": {
                        "type": "string",
                        "enum": ["celsius", "fahrenheit"],
                        "description": "温度单位，默认为 celsius",
                    },
                },
                "required": ["location"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "计算数学表达式，支持基本运算和数学函数（sin, cos, sqrt, log 等）",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "数学表达式，如 '2 + 3 * 4', 'sqrt(144)', 'sin(pi/2)'",
                    },
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "获取当前时间",
            "parameters": {
                "type": "object",
                "properties": {
                    "timezone": {
                        "type": "string",
                        "description": "时区，默认为 Asia/Shanghai",
                    },
                },
                "required": [],
            },
        },
    },
]


# ============================================================
# 辅助函数
# ============================================================
def execute_tool_call(tool_name: str, arguments: dict) -> str:
    """执行工具调用并返回结果。"""
    func = TOOL_REGISTRY.get(tool_name)
    if not func:
        return json.dumps({"error": f"Unknown tool: {tool_name}"})
    try:
        result = func(**arguments)
        return json.dumps(result, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": str(e)})


def print_tool_call(call):
    """打印工具调用信息。"""
    print(f"  🔧 工具调用: {call.function.name}")
    print(f"     参数: {call.function.arguments}")


def print_tool_result(result: str):
    """打印工具执行结果。"""
    print(f"  📋 执行结果: {result}")


# ============================================================
# 1. 单次工具调用
# ============================================================
def single_tool_call():
    """
    单次工具调用：模型判断需要调用一个工具来回答问题。
    流程：用户提问 -> 模型返回 tool_calls -> 执行工具 -> 将结果返回模型 -> 模型生成最终回复
    """
    print("=" * 60)
    print("1. 单次工具调用")
    print("=" * 60)

    messages = [
        {"role": "system", "content": "你是一个智能助手，可以使用工具来帮助用户。请根据工具返回的结果回答问题。"},
        {"role": "user", "content": "北京今天天气怎么样？"},
    ]

    print(f"\n用户: {messages[-1]['content']}")

    # 第一轮：模型决定调用工具
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",  # 让模型自动决定是否调用工具
        temperature=0.9,
        top_p=1.0,
    )

    assistant_message = response.choices[0].message

    # 检查是否有工具调用
    if assistant_message.tool_calls:
        print("\n模型决定调用工具:")
        for call in assistant_message.tool_calls:
            print_tool_call(call)

        # 将助手消息（含 tool_calls）加入历史
        messages.append(assistant_message)

        # 执行每个工具调用并将结果加入历史
        for call in assistant_message.tool_calls:
            args = json.loads(call.function.arguments)
            result = execute_tool_call(call.function.name, args)
            print_tool_result(result)

            messages.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": result,
            })

        # 第二轮：模型根据工具结果生成最终回复
        final_response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            temperature=0.9,
            top_p=1.0,
        )

        final_answer = final_response.choices[0].message.content
        print(f"\n最终回复: {final_answer}")
    else:
        print(f"\n模型直接回复（未调用工具）: {assistant_message.content}")


# ============================================================
# 2. 多轮工具循环
# ============================================================
def multi_tool_loop():
    """
    多轮工具循环：模型可能需要连续调用多个工具来完成任务。
    示例：用户问一个需要多个工具协作的复杂问题。
    """
    print("\n" + "=" * 60)
    print("2. 多轮工具循环")
    print("=" * 60)

    messages = [
        {"role": "system", "content": "你是一个智能助手，可以使用工具来帮助用户。请根据需要调用工具来获取信息。"},
        {"role": "user", "content": "现在几点了？另外帮我算一下，如果北京现在 28 度，转换成华氏度是多少？"},
    ]

    print(f"\n用户: {messages[-1]['content']}")

    max_rounds = 5  # 防止无限循环
    for round_num in range(max_rounds):
        print(f"\n--- 第 {round_num + 1} 轮 ---")

        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            temperature=0.9,
            top_p=1.0,
        )

        assistant_message = response.choices[0].message

        if assistant_message.tool_calls:
            print("模型调用工具:")
            for call in assistant_message.tool_calls:
                print_tool_call(call)

            messages.append(assistant_message)

            for call in assistant_message.tool_calls:
                args = json.loads(call.function.arguments)
                result = execute_tool_call(call.function.name, args)
                print_tool_result(result)

                messages.append({
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": result,
                })
        else:
            # 模型不再调用工具，生成最终回复
            final_answer = assistant_message.content
            print(f"\n最终回复: {final_answer}")
            break
    else:
        print("\n⚠️ 达到最大工具调用轮数限制")


# ============================================================
# 3. 强制工具调用
# ============================================================
def forced_tool_call():
    """
    强制工具调用：通过 tool_choice 参数强制模型调用指定工具。
    - tool_choice="required": 强制调用至少一个工具
    - tool_choice={"type": "function", "function": {"name": "get_weather"}}: 强制调用指定工具
    """
    print("\n" + "=" * 60)
    print("3. 强制工具调用")
    print("=" * 60)

    # 强制调用特定工具
    messages = [
        {"role": "user", "content": "你好！"},
    ]

    print(f"\n用户: {messages[-1]['content']}")
    print("强制调用 get_current_time 工具...")

    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=TOOLS,
        tool_choice={
            "type": "function",
            "function": {"name": "get_current_time"}
        },
        temperature=0.9,
        top_p=1.0,
    )

    assistant_message = response.choices[0].message
    if assistant_message.tool_calls:
        for call in assistant_message.tool_calls:
            print_tool_call(call)
            args = json.loads(call.function.arguments)
            result = execute_tool_call(call.function.name, args)
            print_tool_result(result)


# ============================================================
# 4. 工具调用结果解析
# ============================================================
def parse_tool_call_response():
    """
    解析工具调用响应的完整结构。
    """
    print("\n" + "=" * 60)
    print("4. 工具调用响应结构解析")
    print("=" * 60)

    messages = [
        {"role": "user", "content": "帮我算一下 sqrt(144) + sin(pi/2) 等于多少"},
    ]

    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",
        temperature=0.9,
        top_p=1.0,
    )

    msg = response.choices[0].message

    print(f"\n用户: {messages[-1]['content']}")
    print(f"\n响应结构:")
    print(f"  role: {msg.role}")
    print(f"  content: {msg.content}")

    if msg.tool_calls:
        print(f"  tool_calls ({len(msg.tool_calls)} 个):")
        for i, call in enumerate(msg.tool_calls):
            print(f"    [{i}] id: {call.id}")
            print(f"        type: {call.type}")
            print(f"        function.name: {call.function.name}")
            print(f"        function.arguments: {call.function.arguments}")
            print(f"        解析后参数: {json.loads(call.function.arguments)}")


# ============================================================
# 主函数
# ============================================================
if __name__ == "__main__":
    print("Hy3 API Example 04: Tool Calling")
    print("=" * 60)

    try:
        single_tool_call()
        multi_tool_loop()
        forced_tool_call()
        parse_tool_call_response()

        print("\n" + "=" * 60)
        print("✅ 所有示例运行完成！")

    except Exception as e:
        print(f"\n❌ 运行出错: {e}")
        import traceback
        traceback.print_exc()
        print("请确保 vLLM/SGLang 服务已启动，并启用了工具调用:")
        print("  vllm serve ... --tool-call-parser hy_v3 --enable-auto-tool-choice")
