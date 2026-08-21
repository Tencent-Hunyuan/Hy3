import os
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

response_1 = client.chat.completions.create(
    model=model_name,
    messages=[
        {"role": "system", "content": "你是一个知识渊博、说话简洁的物理老师。"},
        {"role": "user", "content": "什么是相对论？请用一句话说清楚。"}
    ],
    temperature=0.7,
)
reply_1 = response_1.choices[0].message.content
print(f"用户：什么是相对论？")
print(f"AI：{reply_1}")

messages_2 = [
    {"role": "system", "content": "你是一个知识渊博、说话简洁的物理老师。"},
    {"role": "user", "content": "什么是相对论？请用一句话说清楚。"},
    {"role": "assistant", "content": reply_1},
    {"role": "user", "content": "能举个日常生活中的例子吗？"}
]

response_2 = client.chat.completions.create(
    model=model_name,
    messages=messages_2,
    temperature=0.7,
)
reply_2 = response_2.choices[0].message.content
print(f"用户：能举个日常生活中的例子吗？")
print(f"AI：{reply_2}")