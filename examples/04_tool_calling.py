from openai import OpenAI
from dotenv import load_dotenv
import os
import json

load_dotenv()
client = OpenAI(
    api_key=os.getenv("HY3_API_KEY"),
    base_url=os.getenv("HY3_BASE_URL")
)
model_name = os.getenv("HY3_MODEL")

# 工具函数定义：获取城市天气（模拟数据）
def get_weather(city: str):
    mock_data = {
        "深圳": "28~33℃，多云，微风",
        "北京": "22~29℃，晴天"
    }
    return mock_data.get(city, f"暂无{city}天气数据")

# 工具描述结构体，遵循OpenAI function calling标准
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "获取指定城市的当前天气信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称，例如：北京、深圳"
                    }
                },
                "required": ["city"]
            }
        }
    }
]

# 初始对话上下文
messages = [
    {"role": "user", "content": "深圳今天天气怎么样？"}
]

# 第一轮请求：模型自主判断是否调用工具
resp_tool = client.chat.completions.create(
    model=model_name,
    messages=messages,
    tools=tools,
    tool_choice="auto"
)
msg = resp_tool.choices[0].message
# 第一轮：先输出文本内容，再输出JSON
print("=====【第一轮模型工具调用内容】=====")
print(msg)
print("\n=====【第一轮工具调用完整原始响应JSON】=====")
print(json.dumps(resp_tool.model_dump(), ensure_ascii=False, indent=2))

# 判定存在工具调用，执行本地逻辑并回填结果
if msg.tool_calls:
    # 将模型工具调用消息存入上下文
    messages.append(msg)
    # 遍历多工具调用（兼容多函数场景）
    for tool_call in msg.tool_calls:
        func_name = tool_call.function.name
        args = json.loads(tool_call.function.arguments)
        # 匹配本地函数执行
        if func_name == "get_weather":
            res_data = get_weather(args["city"])
        else:
            res_data = "不存在该工具方法"
        # 工具结果回写到对话上下文
        messages.append({
            "role": "tool",
            "tool_call_id": tool_call.id,
            "name": func_name,
            "content": res_data
        })
    # 第二轮请求：传入工具返回数据，生成自然语言最终回答
    resp_final = client.chat.completions.create(
        model=model_name,
        messages=messages,
        tools=tools
    )
    # 第二轮：先输出文本回答，再输出JSON，满足你的顺序要求
    print("\n=====【模型最终自然语言回答】=====")
    print(resp_final.choices[0].message.content)
    print("\n=====【第二轮最终回答完整原始响应JSON】=====")
    print(json.dumps(resp_final.model_dump(), ensure_ascii=False, indent=2))
else:
    # 无工具调用场景兜底
    print("\n=====【模型直接回答，未触发工具调用】=====")
    print(msg.content)