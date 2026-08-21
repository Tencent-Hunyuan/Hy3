import os
import json
from dotenv import load_dotenv
from openai import OpenAI

script_dir = os.path.dirname(os.path.abspath(__file__))
env_path = os.path.join(script_dir, '.env')
load_dotenv(dotenv_path=env_path)

api_key = os.getenv("DEEPSEEK_API_KEY")
base_url = os.getenv("BASE_URL")
model_name = os.getenv("MODEL_NAME")

if not api_key:
    print("错误：未读取到 API Key")
    exit(1)

client = OpenAI(base_url=base_url, api_key=api_key)

tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询指定城市的实时天气信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {"type": "string", "description": "城市名称"}
                },
                "required": ["location"]
            }
        }
    }
]

def execute_weather(location):
    return f"{location}今天天气晴朗，气温 25 摄氏度，微风。"

user_question = "北京今天天气怎么样？"

response = client.chat.completions.create(
    model=model_name,
    messages=[{"role": "user", "content": user_question}],
    tools=tools,
    tool_choice="auto"
)

response_message = response.choices[0].message

if response_message.tool_calls:
    tool_call = response_message.tool_calls[0]
    function_args = json.loads(tool_call.function.arguments)
    location = function_args.get("location")
    weather_result = execute_weather(location)
    
    messages = [
        {"role": "user", "content": user_question},
        response_message,
        {"role": "tool", "tool_call_id": tool_call.id, "content": weather_result}
    ]
    
    final_response = client.chat.completions.create(
        model=model_name,
        messages=messages,
    )
    print(final_response.choices[0].message.content)
else:
    print(response_message.content)