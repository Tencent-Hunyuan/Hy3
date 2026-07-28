"""
04_tool_calling.py — Hy3 API 函数调用 (Tool Calling) 示例

演示内容:
  1. 单次工具调用: 模型选择工具并填充参数
  2. 多轮工具循环: 调用工具 → 注入结果 → 模型生成最终回答

运行方式:
  export OPENROUTER_API_KEY="sk-or-..."
  python 04_tool_calling.py
  python 04_tool_calling.py --mode multi_round
"""

import os
import json
import argparse
import requests
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
)

MODEL = "tencent/hy3"


def get_weather(latitude: float, longitude: float) -> str:
    url = f"https://api.open-meteo.com/v1/forecast?latitude={latitude}&longitude={longitude}&current=temperature_2m,wind_speed_10m"
    try:
        resp = requests.get(url, timeout=10)
        data = resp.json()
        temp = data["current"]["temperature_2m"]
        wind = data["current"]["wind_speed_10m"]
        return json.dumps({"temperature_celsius": temp, "wind_speed_kmh": wind, "latitude": latitude, "longitude": longitude})
    except Exception as e:
        return json.dumps({"error": str(e)})


TOOLS = [{
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "获取指定经纬度的当前气温和风速 (摄氏度)",
        "parameters": {
            "type": "object",
            "properties": {
                "latitude": {"type": "number", "description": "纬度 (-90 到 90)"},
                "longitude": {"type": "number", "description": "经度 (-180 到 180)"},
            },
            "required": ["latitude", "longitude"],
        },
    },
}]

TOOL_FUNCTIONS = {"get_weather": get_weather}


def single_tool_call():
    print("=" * 60)
    print("[单次工具调用]")
    print("=" * 60)
    messages = [{"role": "user", "content": "巴黎今天的天气怎么样？"}]
    print(f"\n📝 用户: {messages[0]['content']}\n")

    response = client.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS, tool_choice="auto")
    assistant_msg = response.choices[0].message

    if assistant_msg.tool_calls:
        for tc in assistant_msg.tool_calls:
            func_name = tc.function.name
            func_args = json.loads(tc.function.arguments)
            print(f"  🔧 工具调用: {func_name}({func_args})")
            result = TOOL_FUNCTIONS[func_name](**func_args)
            print(f"     结果: {result[:100]}...")
            messages.append(assistant_msg)
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})

        final_response = client.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS)
        print(f"\n🟢 最终回答:\n{final_response.choices[0].message.content}")
    else:
        print(f"\n🟢 模型直接回答:\n{assistant_msg.content}")


def multi_round_tool_loop():
    print("=" * 60)
    print("[多轮工具循环]")
    print("=" * 60)
    messages = [{"role": "user", "content": "东京今天的天气怎么样？"}]
    print(f"\n📝 第1轮: {messages[0]['content']}")

    def chat_with_tools(user_message):
        nonlocal messages
        messages.append({"role": "user", "content": user_message})
        for _ in range(5):
            response = client.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS, tool_choice="auto")
            msg = response.choices[0].message
            if msg.tool_calls:
                messages.append(msg)
                for tc in msg.tool_calls:
                    result = TOOL_FUNCTIONS[tc.function.name](**json.loads(tc.function.arguments))
                    messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})
            else:
                return msg.content
        return "⚠️ 工具调用次数超限"

    answer1 = chat_with_tools("东京今天的天气怎么样？")
    print(f"\n🟢 回答: {answer1[:100]}...\n")
    answer2 = chat_with_tools("那纽约呢？和东京对比一下。")
    print(f"\n🟢 回答: {answer2[:100]}...")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["single", "multi_round"], default="single")
    args = parser.parse_args()
    if args.mode == "single":
        single_tool_call()
    else:
        multi_round_tool_loop()


if __name__ == "__main__":
    main()
